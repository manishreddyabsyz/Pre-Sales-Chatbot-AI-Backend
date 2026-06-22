@echo off

REM Set working dir
cd /D "%~dp0"

helm upgrade --install --kube-context=docker-desktop "inbox-service-be" "../../charts" 