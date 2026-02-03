@echo off
echo ========================================================
echo  Pushing MEDPAL to GitHub (Interactive Mode)
echo ========================================================
echo.
echo Current Remote URL:
git remote -v
echo.
echo Pushing to 'main' branch...
echo If a window pops up asking to sign in to GitHub, please do so!
echo.
git push -u origin main
echo.
if %content% neq 0 (
    echo [ERROR] Push failed. 
    echo Please make sure you are signed in and have permissions for this Private repo.
) else (
    echo [SUCCESS] Code pushed successfully!
)
pause
