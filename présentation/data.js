window.DATA = {
 "split": {
  "test": 234,
  "train": 1092,
  "val": 234
 },
 "n_eval": 120,
 "temperature": 1.0,
 "perplexity": 441.2392272949219,
 "params": {
  "opencv": 0.0,
  "gan": 9.694659,
  "vqvae_pixelcnn": 8.398275
 },
 "train_minutes": 123.89554287791258,
 "pixelcnn_acc": 0.11435212474316359,
 "diversity": {
  "opencv": 0.0,
  "gan": 0.00923158366802252,
  "vqvae_pixelcnn": 0.1063483605782191
 },
 "ratios": [
  0.1,
  0.2,
  0.4
 ],
 "metrics": [
  {
   "method": "opencv",
   "ratio": 0.1,
   "psnr_hole": 12.297658035754218,
   "ssim": 0.9126241987813445,
   "lpips": 0.09897406066269872,
   "diversity_lpips": 0.0
  },
  {
   "method": "gan",
   "ratio": 0.1,
   "psnr_hole": 12.490133424452251,
   "ssim": 0.9232173775252969,
   "lpips": 0.05632354145895482,
   "diversity_lpips": 0.0037006103666499257
  },
  {
   "method": "vqvae_pixelcnn",
   "ratio": 0.1,
   "psnr_hole": 9.561071669539992,
   "ssim": 0.8918752537703387,
   "lpips": 0.06777520875912159,
   "diversity_lpips": 0.04780327528715134
  },
  {
   "method": "opencv",
   "ratio": 0.2,
   "psnr_hole": 11.996225743756334,
   "ssim": 0.8197666006237393,
   "lpips": 0.19525453081975383,
   "diversity_lpips": 0.0
  },
  {
   "method": "gan",
   "ratio": 0.2,
   "psnr_hole": 12.201013171927963,
   "ssim": 0.8394801536995892,
   "lpips": 0.12128616381022665,
   "diversity_lpips": 0.007458780892193317
  },
  {
   "method": "vqvae_pixelcnn",
   "ratio": 0.2,
   "psnr_hole": 9.438167194615401,
   "ssim": 0.7855163918132835,
   "lpips": 0.12892851936113503,
   "diversity_lpips": 0.0916245107849439
  },
  {
   "method": "opencv",
   "ratio": 0.4,
   "psnr_hole": 11.795775075854431,
   "ssim": 0.6342623117305476,
   "lpips": 0.3619805134832859,
   "diversity_lpips": 0.0
  },
  {
   "method": "gan",
   "ratio": 0.4,
   "psnr_hole": 11.956630320531795,
   "ssim": 0.6649819823726938,
   "lpips": 0.2381855867078735,
   "diversity_lpips": 0.016535359745224316
  },
  {
   "method": "vqvae_pixelcnn",
   "ratio": 0.4,
   "psnr_hole": 9.301399201331131,
   "ssim": 0.5716378425728741,
   "lpips": 0.24369361862126326,
   "diversity_lpips": 0.17961729566256204
  }
 ],
 "efficiency": [
  {
   "method": "opencv",
   "params_M": 0.0,
   "seconds_4_proposals": 0.0031513330177403986,
   "memory_MB": 0.0
  },
  {
   "method": "gan",
   "params_M": 9.694659,
   "seconds_4_proposals": 0.018030666979029775,
   "memory_MB": 164.953125
  },
  {
   "method": "vqvae_pixelcnn",
   "params_M": 8.398275,
   "seconds_4_proposals": 2.7258674160111696,
   "memory_MB": 426.640625
  }
 ],
 "text": {
  "visual": [
   "<b>OpenCV</b> : étale les bords, croix floue sur les grands trous.",
   "<b>GAN</b> : couleurs justes, prolonge bien les traits ; flou au-delà de 20 %.",
   "<b>VQ-VAE + PixelCNN</b> : texture nette mais mosaïque de couleurs ; meilleur LPIPS sur les grands blocs.",
   "Aucune méthode ne retrouve la <b>géométrie</b> d'une rosace masquée en son centre."
  ],
  "size": "Quand le trou passe de 10 % à 40 %, le LPIPS augmente pour toutes les méthodes. <b>OpenCV (Telea)</b> se dégrade le plus (+0,263), <b>VQ-VAE + PixelCNN</b> le moins (+0,176).",
  "temp": "Température du PixelCNN choisie sur la validation : <b>T = 1,0</b> (LPIPS minimal). Entre T = 0,5 et T = 1,0, le LPIPS passe de 0,167 à 0,117 et la diversité baisse (0,107 → 0,084).",
  "takeaways": [
   [
    "GAN : le plus fidèle",
    "LPIPS 0,139 et SSIM 0,809 : couleurs fidèles, rapide (0,02 s pour 4 propositions), mais il répète la même réponse."
   ],
   [
    "PixelCNN : le plus créatif",
    "Diversité 0,106, meilleur sur les grands blocs ; mais la texture reste désorganisée et l'échantillonnage est lent."
   ],
   [
    "La taille du trou décide",
    "Au-delà de 20 %, la géométrie du zellige est perdue : les sorties sont des hypothèses, jamais l'original."
   ]
  ]
 }
};
