@echo off
chcp 65001 >nul
echo 正在打包企业微信智能助手...
echo.

pip install pyinstaller -q

pyinstaller --noconfirm --onefile --windowed ^
    --name "企业微信智能助手" ^
    --add-data "config.json;." ^
    --hidden-import "PySide6" ^
    --hidden-import "win32gui" ^
    --hidden-import "win32con" ^
    --hidden-import "win32ui" ^
    --hidden-import "keyboard" ^
    --hidden-import "pyperclip" ^
    --hidden-import "PIL" ^
    --hidden-import "volcenginesdkarkruntime" ^
    --collect-all "PySide6" ^
    main.py

echo.
if exist "dist\企业微信智能助手.exe" (
    echo 打包完成！
    echo 输出文件: dist\企业微信智能助手.exe
) else (
    echo 打包失败，请检查错误信息。
)

pause
