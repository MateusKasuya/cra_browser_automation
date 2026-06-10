# Automação de upload no CRA-PR

Automação que faz login no [CRA-PR](https://crapr.crabr.com.br/crapr/site/admin.php), navega até **Menu > Confirmação > Upload Confirmação** e envia os arquivos de um diretório local.

## Requisitos

- [uv](https://docs.astral.sh/uv/)
- Credenciais de acesso ao CRA-PR

## Instalação

```sh
uv sync
uv run playwright install chromium
cp .env.example .env   # preencha CRA_LOGIN e CRA_SENHA
```

## Uso

```sh
# Envia todos os arquivos de ./arquivos (padrão)
uv run cra-upload

# Envia os arquivos de um diretório específico
uv run cra-upload --dir /caminho/para/arquivos

# Envia um único arquivo
uv run cra-upload --file /caminho/para/arquivo.txt

# Sem janela do navegador
uv run cra-upload --headless
```

## Modo descoberta (primeira configuração)

As telas pós-login variam por perfil de acesso. Para mapear os seletores da tela de upload:

```sh
uv run cra-upload --discover
```

O script faz o login e abre o Playwright Inspector. Navegue até *Menu > Confirmação > Upload Confirmação* e clique em **Resume (▶)** no Inspector — o HTML e um screenshot da tela serão salvos em `discovery/` para ajuste dos seletores.

## Saídas

Para cada arquivo, o resultado é classificado pela resposta do site:

- `[OK]` — alerta de sucesso (`alert-success`)
- `[RECUSADO]` — alerta de erro do site (`alert-danger`), ex.: "O nome do arquivo não está no Padrão Febraban!"
- `[INDEFINIDO]` — resposta sem alerta reconhecido; conferir o screenshot
- `[FALHA]` — erro no fluxo da automação (login, navegação, timeout)

Além disso:

- `logs/AAAA-MM-DD.log` — log de cada execução
- `screenshots/` — evidência do resultado de cada upload e de falhas
- Exit code ≠ 0 quando qualquer arquivo não termina em `[OK]`

> Nota: a tela informa **horário limite para envio: 14:00h**. A mensagem exata
> de sucesso ainda será confirmada com o primeiro arquivo real válido.
