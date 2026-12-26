: "${S:?carpeta de trabajo}"; export LD_LIBRARY_PATH=$S/mm/r/envs/mvs/lib PATH=$S/mm/r/envs/mvs/bin:$PATH; cd $S/r3/$1/und; set -e
InterfaceCOLMAP -i . -o s.mvs --image-folder images/ -w . ; echo PASO1; DensifyPointCloud s.mvs -o d.mvs -w . --resolution-level $2 --number-views 6 ; echo PASO2
ReconstructMesh d.mvs -p d.ply -o m.ply -w . ; echo PASO3
TextureMesh d.mvs -m m.ply -o t.glb -w . --export-type glb ; echo PASO4
