@echo off
rem 全局命令包装器:把本脚本所在目录的 skill_sync.py 暴露为 skill-sync 命令。
rem 安装:把本文件所在目录加入 PATH,或在任意目录放置本文件与 skill_sync.py。
python "%~dp0skill_sync.py" %*
