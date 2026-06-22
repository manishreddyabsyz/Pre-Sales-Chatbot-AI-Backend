@echo off

set tag=%1

if not defined tag set tag=0.1.9-beta

echo Tag %tag% will be used

docker build ../../ ^
	--file ../../Dockerfile ^
	--tag daenerio/cb-data-uploader:%tag% ^
	--network=host

@rem docker push daenerio/cb-data-uploader:0.1.0-beta