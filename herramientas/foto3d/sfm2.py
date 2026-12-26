import pycolmap,sys,pathlib,shutil,numpy as np,cv2
w=pathlib.Path(sys.argv[1]);src=sys.argv[2];ids=[i for r in sys.argv[3].split(',') for i in range(*map(int,r.split(':')))]
shutil.rmtree(w,ignore_errors=True);(w/'img').mkdir(parents=True)
for i in ids:
    im=cv2.imread(src%i);h=max(im.shape[:2]);im=im if h<=1400 else cv2.resize(im,None,fx=1400/h,fy=1400/h,interpolation=cv2.INTER_AREA);cv2.imwrite(str(w/'img'/f'{i:04d}.jpg'),im,[1,97])
e=pycolmap.FeatureExtractionOptions();e.sift.max_num_features=3500;e.num_threads=2
d=w/'d.db';pycolmap.extract_features(d,w/'img',extraction_options=e,camera_mode=pycolmap.CameraMode.PER_IMAGE if len(sys.argv)>4 else pycolmap.CameraMode.SINGLE);pycolmap.match_exhaustive(d)
o=pycolmap.IncrementalPipelineOptions();o.mapper.init_min_tri_angle=3;o.mapper.init_min_num_inliers=60;o.min_model_size=5
R=pycolmap.incremental_mapping(d,w/'img',w,o)
for r in R.values():
    I=sorted([i for i in r.images.values() if i.has_pose],key=lambda i:i.name);C=np.array([i.projection_center() for i in I]);P=np.median([p.xyz for p in r.points3D.values()],0);v=C-P;v/=np.linalg.norm(v,axis=1)[:,None]
    print('SFM',w,len(I),'de',len(ids),r.num_points3D(),'puntos err',round(r.compute_mean_reprojection_error(),2),'rodea',np.degrees(np.arccos(np.clip(v@v.T,-1,1))).max().round(1),I[0].name,I[-1].name,flush=True)
r=max(R.values(),key=lambda r:r.num_reg_images());(w/'sp').mkdir(exist_ok=True);r.write(w/'sp');pycolmap.undistort_images(w/'und',w/'sp',w/'img');print('und ok')
