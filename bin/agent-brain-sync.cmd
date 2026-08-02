@echo off
rem Global wrapper: expose skill_sync.py as the "agent-brain-sync" command.
rem Install: put this dir on PATH, or place this file next to skill_sync.py.
python "%~dp0..\skill_sync.py" %*
