# Validação — 27/11/2026

Ambiente: Windows, Python 3.12.14, PyQt6/Qt 6.10.2, pygame-ce 2.5.6 (SDL), Watchdog 6.0.0.

## Resultado atual

27 testes automatizados aprovados. `pip check` sem dependências incompatíveis; diagnósticos do editor sem erros. A configuração de prompts, variáveis e categorias foi renderizada em Qt offscreen e inspecionada.

## Áudio

O teste que segurava o GIL da interface por 1,2 segundo falhou com SDL no mesmo processo: os canais não encerravam no prazo. A implementação final executa SDL em um processo separado, comunicado por comandos JSON pequenos. Removidos o mixer PCM Python e o callback QAudioSink da interface.

O mesmo teste agora confirma 12 canais simultâneos, todos encerrados durante a ocupação da interface, e início do próximo efeito sem espera adicional. O teste automatizado usa o driver SDL dummy, sem emitir áudio. Outro teste iniciou o serviço real via pythonw, confirmou o driver WASAPI, zero canais ocupados e encerramento com código zero. Isso verifica inicialização e independência da interface; a ausência perceptual do estalo e a intensidade do reverb precisam ser confirmadas nos fones/caixas do usuário.

Os WAVs preparados mantêm primeira/última amostra zero e pico de no máximo 55% da escala. Os arquivos baixados permanecem intactos. Há 64 canais; não há reinício do dispositivo por clique nem disputa do callback de áudio com o GIL da interface. O processamento dos arquivos ocorre somente na ferramenta de construção, nunca ao clicar.

## Configuração e navegação

- Substituição de variáveis personalizadas no texto e no destino; rejeição de nomes reservados e de marcadores desconhecidos antes de criar saídas.
- Adição e renomeação de categorias preservando a associação do prompt.
- Inclusão de variável no cursor e persistência de caminhos, categorias e ordem dos prompts ao reabrir.
- Abas principais reordenáveis mantendo a navegação para a página correta e a seleção após redesenhar a interface.
- Seções de configurações e abas de prompts reordenáveis; ordem aplicada ao salvar.
- Exclusão confirmada/cancelada de prompts, sem reaparecimento após reiniciar.
- Preview e salvamento sem efeitos de clique duplicados; volume zero sem comandos de reprodução.

## Regressões preservadas

Testes de nomes Unicode, colisões, Proxies, bloqueio de placeholders online, classificação persistida, manifesto, comandos de plugins, diário de renomeação, recuperação e reversão. Trava de projeto e proteção contra alteração externa continuam cobertas. Remover take preserva os arquivos e retorna as mídias à classificação. Fechar projeto libera a trava; remover recente apaga somente o atalho.

Mover uma mídia entre takes preserva o cartão, o editor, a rolagem e a janela. O monitor legado permanece apenas em teste isolado, sem ser instanciado no aplicativo.

## Amostra de recursos

Smoke test sintético com quatro arquivos, dois takes e eventos Qt a cada 50 ms:

| Medida | Resultado |
| --- | --- |
| Observação ociosa | 10,03 s |
| CPU ociosa, percentual de um núcleo | 0,312% |
| Working set da interface | 65,05 MiB |
| Abertura do projeto fictício | 0,953 s |

A medição não inclui o processo separado de áudio; não representa o consumo total nem um benchmark com a biblioteca real. Reproduzir com `tools/verify_desktop.py`.

## Verificações ainda necessárias

Audição no dispositivo do usuário; resultados reais dos plugins e importação no Premiere; exports 16:9/9:16; Nextcloud com placeholders reais; suspensão/retomada do Windows; bibliotecas grandes; empacotamento de executável independente.

## Pacote Windows 1.0.0

Gerados o executável portátil e ZIP Windows x64 com PyInstaller 6.22.3.
O executável final foi executado fora da pasta do projeto, com dados temporários:
interface com duas abas, quatro seções de configuração, sete SFX incluídos,
serviço de áudio inicializado e encerrado, saída zero. Captura do editor de
prompts inspecionada. ZIP com 217 entradas verificado sem erro de integridade.

A suíte de 29 testes teve uma divergência na taxa de amostragem do efeito select,
substituído por um arquivo a 48 kHz. O arquivo do usuário foi preservado;
a validação passou a aceitar 44,1/48 kHz, extremidades próximas de zero e pico
até 65%. Os dois testes de áudio passaram após esse ajuste; os outros 27 já
haviam passado na execução completa. O SDL carrega o arquivo atualizado.
