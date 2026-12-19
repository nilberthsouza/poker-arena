# Gera dist/PokerArena-windows.zip. Requer a interface já compilada em web/dist.
set -euo pipefail
python -m PyInstaller desktop.py --name PokerArena --noconfirm --clean --console \
  --add-data "web/dist:web/dist" \
  --collect-submodules uvicorn --collect-submodules websockets
cp LICENSE dist/PokerArena/LICENSE.txt
printf 'Abra PokerArena.exe. O jogo aparece no navegador.\r\nFeche a janela preta para encerrar.\r\nUso nao comercial: veja LICENSE.txt.\r\n' > dist/PokerArena/LEIA-ME.txt
cd dist && python -m zipfile -c PokerArena-windows.zip PokerArena/
