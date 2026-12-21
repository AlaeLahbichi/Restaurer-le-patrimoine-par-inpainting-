/* décor 3D : carreaux de zellige en céramique émaillée (three.js local, fonctionne hors ligne) */
import * as THREE from "./lib/three.module.min.js";
const canvas = document.getElementById("bg3d");
const renderer = new THREE.WebGLRenderer({canvas, antialias:true, alpha:true});
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
const scene = new THREE.Scene();
scene.fog = new THREE.Fog(0x0a1020, 14, 34);
const camera = new THREE.PerspectiveCamera(40, 1, .1, 100);

scene.add(new THREE.AmbientLight(0x8090b0, .55));
const key = new THREE.DirectionalLight(0xfff1d6, 2.2); key.position.set(4, 6, 8); scene.add(key);
const rim = new THREE.PointLight(0xd9a441, 40, 30); rim.position.set(-6, -2, 6); scene.add(rim);
const fill = new THREE.PointLight(0x2f6fd6, 25, 30); fill.position.set(6, -4, 4); scene.add(fill);

const glaze = (hex) => new THREE.MeshPhysicalMaterial({color:hex, roughness:.28, metalness:.05, clearcoat:1, clearcoatRoughness:.12, transparent:true});
const COLS = [0x0f8a64, 0x1d4e89, 0xd9a441, 0xf3efe6, 0x16181d, 0xc2553a];

function starShape(R, r, n=8){
  const s = new THREE.Shape();
  for (let i=0;i<2*n;i++){ const a = i*Math.PI/n + Math.PI/(2*n); const rad = i%2? r : R;
    const x = Math.cos(a)*rad, y = Math.sin(a)*rad; i? s.lineTo(x,y) : s.moveTo(x,y); }
  s.closePath(); return s;
}
function polyShape(n, R, rot=0){
  const s = new THREE.Shape();
  for (let i=0;i<n;i++){ const a = rot + i*2*Math.PI/n; const x=Math.cos(a)*R, y=Math.sin(a)*R; i? s.lineTo(x,y) : s.moveTo(x,y); }
  s.closePath(); return s;
}
const ext = {depth:.12, bevelEnabled:true, bevelThickness:.03, bevelSize:.03, bevelSegments:2};
const geoStar = new THREE.ExtrudeGeometry(starShape(.5,.3), ext); geoStar.center();
const geoOct  = new THREE.ExtrudeGeometry(polyShape(8,.24,Math.PI/8), ext); geoOct.center();
const geoSq   = new THREE.ExtrudeGeometry(polyShape(4,.2,Math.PI/4), ext); geoSq.center();

const field = new THREE.Group(); scene.add(field);
const tiles = [];
const S = 1.06;
for (let i=-9;i<=9;i++) for (let j=-6;j<=6;j++){
  const m = new THREE.Mesh(geoStar, glaze(COLS[(Math.abs(i*3+j*5))%COLS.length]));
  m.position.set(i*S, j*S, 0); field.add(m);
  const o = new THREE.Mesh(geoSq, glaze(COLS[(Math.abs(i+j)+2)%COLS.length]));
  o.position.set(i*S + S/2, j*S + S/2, -.02); field.add(o);
  tiles.push({m, base:m.position.clone(), seed:Math.random()*100}, {m:o, base:o.position.clone(), seed:Math.random()*100});
}
field.rotation.set(-.55, 0, .18);

const hero = new THREE.Group(); scene.add(hero);
const heroParts = [];
const centerGeo = new THREE.ExtrudeGeometry(starShape(1.1,.62,16), ext); centerGeo.center();
const center = new THREE.Mesh(centerGeo, glaze(0xd9a441));
hero.add(center); heroParts.push({m:center, target:new THREE.Vector3(0,0,0)});
for (let ring=1; ring<=3; ring++){
  const n = 8*ring, R = 1.25 + ring*.95;
  for (let k=0;k<n;k++){
    const a = k/n*Math.PI*2;
    const m = new THREE.Mesh(ring===2 ? geoOct : geoStar, glaze(COLS[(k+ring)%COLS.length]));
    const t = new THREE.Vector3(Math.cos(a)*R, Math.sin(a)*R, 0);
    m.scale.setScalar(ring===3? .9 : 1.15);
    m.position.set(t.x*3.5, t.y*3.5, -8 - Math.random()*6);
    m.rotation.z = a;
    hero.add(m); heroParts.push({m, target:t});
  }
}

const grid = new THREE.Group(); scene.add(grid);
const N = 14, cubes = [];
const cubeGeo = new THREE.BoxGeometry(.42,.42,.42);
for (let r=0;r<N;r++) for (let c=0;c<N;c++){
  const hole = r>=4&&r<10&&c>=4&&c<10;
  const m = new THREE.Mesh(cubeGeo, glaze(COLS[(Math.abs(r-6.5)+Math.abs(c-6.5)|0)%COLS.length]));
  m.position.set((c-N/2+.5)*.5, (N/2-r-.5)*.5, 0); grid.add(m); cubes.push({m, hole});
}
const holes = cubes.filter(c=>c.hole);
grid.rotation.set(-.35, .45, .05);

const SCENES = {
  hero:  {cam:[0, 0, 13.5], look:[0,0,0], field:.35, hero:1, grid:0},
  field: {cam:[2.2, -.6, 11], look:[2.6,0,0], field:1, hero:0, grid:0},
  float: {cam:[4.5, 1.2, 15], look:[5,0,0], field:.45, hero:0, grid:0},
  grid:  {cam:[-1.2, 0, 10], look:[-3.4,0,0], field:.25, hero:0, grid:1},
};
let target = SCENES.hero; const mix = {field:.35, hero:1, grid:0};
const camPos = new THREE.Vector3(...target.cam), camLook = new THREE.Vector3(...target.look);
let sceneStart = performance.now();
window.setScene = (name) => { target = SCENES[name] || SCENES.float; sceneStart = performance.now(); };
const first = document.querySelector(".slide.active"); if (first) window.setScene(first.dataset.scene);
grid.position.x = -4.2; hero.position.x = 3.2;

function setOpacity(group, a){ group.visible = a > .01; group.traverse(o=>{ if(o.material) o.material.opacity = a; }); }
function resize(){ const w=innerWidth, h=innerHeight; renderer.setSize(w,h,false); camera.aspect=w/h; camera.updateProjectionMatrix(); }
addEventListener("resize", resize); resize();

const clock = new THREE.Clock(), tmp = new THREE.Vector3();
function tick(){
  const t = clock.getElapsedTime(), since = (performance.now()-sceneStart)/1000;
  camPos.lerp(tmp.set(...target.cam), .035); camera.position.copy(camPos);
  camLook.lerp(tmp.set(...target.look), .035); camera.lookAt(camLook);
  for (const k of ["field","hero","grid"]) mix[k] += (target[k]-mix[k])*.05;
  setOpacity(field, mix.field); setOpacity(hero, mix.hero); setOpacity(grid, mix.grid);

  field.rotation.z = .18 + Math.sin(t*.05)*.05; field.position.y = Math.sin(t*.1)*.3;
  for (const s of tiles){ s.m.position.z = s.base.z + Math.sin(t*.8 + s.seed)*.06; s.m.rotation.z = Math.sin(t*.3+s.seed)*.04; }

  hero.rotation.z = t*.06; hero.rotation.x = Math.sin(t*.3)*.12; hero.rotation.y = Math.sin(t*.23)*.18;
  heroParts.forEach((p,i)=>{ const k = Math.min(1, Math.max(0, since*1.2 - i*.02)); const e = 1-Math.pow(1-k,3);
    p.m.position.lerp(p.target, .02 + e*.06); p.m.rotation.y = Math.sin(t*.7+i)*.15; });
  center.rotation.z = -t*.2;

  grid.rotation.y = .45 + Math.sin(t*.25)*.12;
  const filledCount = Math.floor((since % 9) * 7) - 6;
  cubes.forEach((c,i)=>{
    let z = Math.sin(t*1.2 + i*.15)*.03;
    if (c.hole){ const filled = holes.indexOf(c) < filledCount;
      if (!filled) z = 2.2 + Math.sin(t+i)*.3;
      c.m.scale.setScalar(filled ? 1 : .55); c.m.rotation.x = filled ? 0 : t + i; }
    c.m.position.z += (z - c.m.position.z)*.12;
  });

  rim.position.x = -6 + Math.sin(t*.4)*3; fill.position.y = -4 + Math.cos(t*.3)*2;
  renderer.render(scene, camera);
  requestAnimationFrame(tick);
}
tick();
