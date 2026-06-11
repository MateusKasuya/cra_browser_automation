# Catálogo de retornos do CRA-PR (Upload Confirmação)

Mapa das respostas que o site dá a um envio e da classificação que a automação
aplica a cada uma. Objetivo: nenhuma mensagem "nova" em produção — toda
resposta possível documentada aqui.

## Como a evidência é coletada

Todo envio (produção ou teste) grava automaticamente:

- `logs/retornos.jsonl` — 1 linha JSON por envio: mensagem, todos os alertas
  (texto + classes CSS), diálogos JS, caminho do screenshot e do HTML, duração.
  **É a fonte primária deste catálogo.**
- `screenshots/` — imagem da página de resposta.
- `paginas/` — HTML completo da resposta (permite reanalisar a extração offline).

Para provocar retornos de propósito: `uv run cra-testar-retornos --help`.
Os casos seguros (nomes fora do Padrão Febraban) rodam por padrão e são
recusados antes de qualquer processamento; `--arquivo-real` e `--duplicado`
têm efeito real no CRA e exigem flag explícita.

## Retornos observados

| Mensagem (texto real do site) | Alerta | Classificação | Significado / ação | Observado em |
|---|---|---|---|---|
| `O nome do arquivo não está no Padrão Febraban! <arquivo>` | `alert-danger` | `[RECUSADO]` | Nome fora do padrão. Corrigir o nome e reenviar. | 2026-06-10 |
| `O arquivo <arquivo> já foi enviado em <DD/MM/AAAA>. Arquivo não foi enviado.` | `alert-danger` | `[RECUSADO]` | Duplicidade: o site bloqueia reenvio pelo **nome** do arquivo e informa a data do 1º envio. Nada foi processado de novo; se o envio anterior foi legítimo, não há ação a tomar. | 2026-06-11 |
| `Horário limite para envio: 14:00h` | `alert-info` | ignorado | Aviso fixo, presente em toda visita à tela — não é resposta do envio. | 2026-06-10 |
| `Login e/ou senha incorretos!` | `.alert` (tela de login) | `[FALHA]` (login) | Credenciais do `.env` erradas. | 2026-06-10 |

## Ainda não observados (hipóteses a capturar)

| Situação | Expectativa | Como capturar |
|---|---|---|
| **Sucesso** | suposto `alert-success`; qualquer alerta não reconhecido vira `[INDEFINIDO]` (fail-safe) | Enviar o próximo arquivo **novo** da operação (nunca carregado), de preferência antes das 14:00h. Pode ser pela produção normal (`cra-upload`) — tudo fica registrado — ou via `cra-testar-retornos --arquivo-real CAMINHO`. |
| Arquivo novo após 14:00h | desconhecido (recusa? aceita e processa no dia seguinte?) | Em 11/06/2026 às 14:42 as validações de nome e duplicidade rodaram normalmente — o envio não é bloqueado de cara após o horário. Falta ver um arquivo novo passar dessas validações fora do horário. |
| Conteúdo inválido com nome válido | desconhecido — não sabemos se há validação de conteúdo | **Não provocar**: nome válido + conteúdo inventado poderia entrar no fluxo real do CRA. Esperar ocorrer naturalmente. |
| Sessão expirada / site fora do ar no meio do envio | `CraError` → `[FALHA]` (sem resposta do site) | Ocorrência natural; já registrado em `retornos.jsonl` com `resultado: "falha"`. |

## Notas de comportamento

- Ordem das validações observada: **nome (Padrão Febraban) → duplicidade → (resto desconhecido)**.
- A duplicidade é verificada pelo **nome** do arquivo; a mensagem traz a data do 1º envio.
- Nome real que passou na validação de nome: `CDS41006.261` — padrão aparente
  `C` + código do participante (`DS4`) + `DDMM` (`1006`) + `.NNN` (sequencial?). Hipótese não confirmada.
- Junto às respostas de recusa aparece um botão **"Ver detalhes"** que abre
  `CraRelatorioLogTransmissaoArquivo` (relatório de log da transmissão, com id
  próprio por tentativa) em outra janela — o site registra cada tentativa de
  envio. Ainda não explorado; candidato a fonte de verdade para observabilidade.
- Classificação fail-safe: alerta não reconhecido → `[INDEFINIDO]`, que conta
  como falha no exit code, até a mensagem ser adicionada aqui e (se preciso)
  em `_extrair_resultado()` (`src/cra_automation/cra.py`).
