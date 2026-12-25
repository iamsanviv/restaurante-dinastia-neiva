import pycolmap,sys,shutil,pathlib,numpy as np
SETS={'carp':{'w':[152,160,166],'c':range(173,242,6)},
'pael':{'w':[713,717,720],'c':range(724,792,6),'f':[890]},
'entr':{'b':range(449,523,7),'c':range(562,588,5),'d':range(590,637,7)},
'entw':{'w':[436,440,444],'f':[890,870,850]}}
n=sys.argv[1];d=pathlib.Path('j')/n;shutil.rmtree(d,ignore_errors=True)
for k,r in SETS[n].items():
    (d/'im'/k).mkdir(parents=True)
    for i in r:shutil.copy(f'f{i:04d}.jpg',d/'im'/k)
pycolmap.logging.minloglevel=2;db=d/'db.db'
eo=pycolmap.FeatureExtractionOptions();eo.sift.max_num_features=6000;eo.sift.peak_threshold=.004;eo.num_threads=1
pycolmap.extract_features(db,d/'im',camera_mode=pycolmap.CameraMode.PER_FOLDER,extraction_options=eo)
mo=pycolmap.FeatureMatchingOptions();mo.guided_matching=True
try:mo.sift.max_ratio=.85
except Exception:pass
pycolmap.match_exhaustive(db,matching_options=mo)
po=pycolmap.IncrementalPipelineOptions();po.num_threads=1;po.multiple_models=True;po.min_model_size=3;po.mapper.init_min_tri_angle=4.0;po.mapper.abs_pose_min_num_inliers=12;po.mapper.abs_pose_min_inlier_ratio=.1
r=pycolmap.incremental_mapping(db,d/'im',d,po)
for k,m in r.items():
    print(n,k,sorted(i.name for i in m.images.values() if i.has_pose),'pts',m.num_points3D(),'err',round(m.compute_mean_reprojection_error(),2),'f',[round(c.params[0]) for c in m.cameras.values()],flush=True)
