@echo off
setlocal
cd /d "%~dp0..\infra"

if not exist node_modules (
  echo Installing CDK dependencies...
  npm install
  if errorlevel 1 exit /b 1
)

echo.
echo Synthesizing CDK stacks...
npx cdk synth
if errorlevel 1 exit /b 1

echo.
echo CDK synth complete.
