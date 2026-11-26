# Validação — 26/11/2026

Ambiente: Windows, Python 3.12.14, PyQt6/Qt 6.10.2, PyQt6-sip 13.13.1 e Watchdog 6.0.0.

## Testes executados

17 testes automatizados aprovados após a revisão de UX e as ações de projetos/prompts/SFX. `pip check` não encontrou dependências incompatíveis na instalação. Diagnósticos do editor não apontaram erros.

As novas verificações cobrem remoção e cancelamento de remoção de take com mídias, preservação de arquivos, liberação da trava ao fechar o projeto, remoção persistente dos recentes, criação/renomeação de páginas de prompt, geração com identificadores estáveis e volume zero sem reprodução. Os sete SFX WAV/MP3/FLAC foram decodificados integralmente pelo Qt sem saída de áudio, usando `tools/verify_sfx.py`. A tela de configurações com o slider e o botão de adicionar página foi inspecionada em captura offscreen.

- Nomes de vídeo e áudio, espaços, acentos, extensão preservada e idempotência.
- Bloqueio de nome original ausente, colisão ignorando caixa, Proxies e escape de diretório.
- Renomeação e reversão sem perda de conteúdo.
- Falha no meio do lote e interrupção entre movimento e atualização do diário.
- Bloqueio quando o arquivo muda desde a revisão.
- Trava de instância e conflito externo de estado.
- Manifesto excluindo mídias ignoradas/não atribuídas; comandos exatos de edição, Motion e Cortes.
- Bloqueio de placeholder Windows antes de abrir conteúdo, simulado no teste.
- Abertura e reabertura da interface com classificação persistida.
- Monitor nativo com deduplicação e ausência de observação/envio por Exports.
- Transferência pelo seletor mantendo a identidade da janela, abas, organizador e cartão; posição de rolagem, editor aberto e take recolhido preservados. Classificação confirmada no JSON e arquivos intactos. Cobertura também para ignorar, retirar do take, busca, filtro e campos de áudio.

## Revisão visual

A interface nativa passou a usar a logo da central Jogos4Gamers, fundo azul escuro, cartões arredondados, ações roxas e indicadores verde-menta das referências fornecidas pelo usuário. A tabela foi substituída por cartões com detalhes expansíveis. As capturas de Organização, Edição e Motion/Cortes foram inspecionadas, incluindo janela de 1050 × 780 com editor aberto.

O teste de regressão falhou antes da correção porque a transferência substituía o widget central. Depois da correção, o mesmo cartão é realocado entre seções persistentes e o teste passa. A validação automatizada é offscreen; a confirmação perceptual no monitor do usuário deve ser feita após reabrir o aplicativo.

A interface foi renderizada em modo Qt offscreen e sua captura foi inspecionada. A medição abaixo é um smoke test, não um benchmark com a biblioteca real do usuário.

## Amostra de consumo

Processo isolado, janela 1500 × 900, projeto fictício com quatro pequenos arquivos, dois takes. O script bombeia eventos Qt a cada 50 ms; isso adiciona atividade à amostra ociosa. Nenhum Premiere, Claude ou processamento de mídia é incluído.

| Medida | Resultado |
| --- | --- |
| Janela de observação ociosa | 10,05 s |
| CPU ociosa, percentual de um núcleo | 0,467% |
| Working set do processo | 57,18 MiB |
| Abertura e classificação do projeto fictício | 0,422 s |
| CPU consumida nessa abertura | 0,359 s |

Reproduzir com `tools/verify_desktop.py`. O resultado varia com máquina, volume de arquivos, sincronização e plataforma Qt. Não mede custo de hidratação, renderização ou execução de plugins.

## Validações ainda necessárias

Uma saída real de cada plugin; importação da timeline no Premiere; exportações reais 16:9/9:16; Nextcloud com placeholders/bloqueios reais; suspensão/retomada do Windows; biblioteca grande; empacotamento e teste do executável independente.
