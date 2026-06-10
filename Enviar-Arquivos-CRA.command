#!/bin/zsh
# Duplo clique para enviar ao CRA-PR todos os arquivos da pasta "arquivos".

export PATH="$HOME/.local/bin:$PATH"
cd "$(dirname "$0")"
mkdir -p arquivos

echo "=============================================="
echo "  Envio de arquivos ao CRA-PR"
echo "=============================================="
echo ""

uv run cra-upload --headless
codigo=$?

echo ""
if [[ $codigo -eq 0 ]]; then
    echo "✅ Tudo certo: todos os arquivos foram aceitos."
else
    echo "⚠️  Atenção: houve recusa ou erro. Leia as mensagens acima."
    echo "   (comprovantes na pasta 'screenshots', registro na pasta 'logs')"
fi
echo ""
read -s -k 1 "ans?Pressione qualquer tecla para fechar esta janela..."
