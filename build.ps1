[CmdletBinding()]
param([string]$Output='build',[ValidateRange(1,16)][int]$Jobs=4,[switch]$VerifyBaseline)
$ErrorActionPreference='Stop'
$argsList=@('-B','-X','utf8',(Join-Path $PSScriptRoot 'build.py'),'--out',$Output,'--jobs',[string]$Jobs)
if($VerifyBaseline){$argsList+='--verify-baseline'}
& python @argsList
if($LASTEXITCODE -ne 0){throw "Firmware build failed with status $LASTEXITCODE"}
