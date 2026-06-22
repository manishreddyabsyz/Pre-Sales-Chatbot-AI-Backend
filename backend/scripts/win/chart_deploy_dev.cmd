@echo off

helm upgrade ^
  cb-data-uploader ^
  ../../charts ^
  --install ^
  --namespace devmyadgm ^
  -f ./helm_configs/registry.yaml ^
  -f ../../devops/configMaps/dev.yaml ^
  --set image.tag=0.1.9-beta