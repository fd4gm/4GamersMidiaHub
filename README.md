# 4Gamers Mídia Hub

Aplicativo desktop Windows em Python/PyQt6 para organizar gravações por take, revisar nomes e preparar pedidos para os plugins do Claude. Implementação inicial das etapas 1 e 2 do [planejamento](4GamersMidiaHub_Planejamento_Codex.md).

## Abrir

O ambiente `.venv` deste projeto já foi instalado e testado. No PowerShell, dentro desta pasta:

```powershell
.\run.ps1
```

Ou execute diretamente:

```powershell
.\.venv\Scripts\python.exe -m midiahub
```

Em outro computador, instale Python 3.12 de 64 bits e execute `setup.ps1`. O parâmetro `-Python` aceita o caminho completo do interpretador. O ambiente virtual não é portátil; recrie-o ao mover o código.

## Uso

1. Selecione a pasta do projeto, como `26-11-25_Ads`. O aplicativo lê apenas `Midia`, excluindo `Proxies`, e guarda os dados em `.4gamersmidiahub`.
2. Adicione takes e selecione várias mídias por vez. Também é possível atribuir arquivos pela lista de mídias não atribuídas. Alterar o take transfere o vínculo; ignorar ou retirar não exclui arquivos.
3. Use **Ajustar** no cartão para editar câmera, focos e fonte do áudio. A prévia é imediata. Nomes padronizados reconhecidos preenchem os takes automaticamente. A busca e os filtros ajudam a encontrar arquivos; **Mover para** transfere o cartão sem recriar a tela ou fechar os detalhes abertos.
4. Clique em **Revisar nomes**, confira a lista e confirme **Aplicar nomes**. Renomear arquivos já importados pode deixá-los offline no Premiere; o Hub não modifica `.prproj`.
5. Na segunda aba, **Preparar no Claude**, todos os prompts aparecem em cartões. Em **Editar as gravações**, escolha Anúncios, Outros vídeos ou um prompt próprio e clique em **Preparar prompt para edição**. O manifesto contém apenas mídias atribuídas e não ignoradas.
6. Para Motion, Cortes ou outro resultado a partir de um vídeo pronto, clique em **Selecionar vídeo para…**. A seleção de arquivos abre diretamente. Confirme que a renderização terminou, escolha o formato e acrescente instruções. Motion permite elementos específicos ou vídeo inteiro.
7. Revise e copie o prompt para o Claude com acesso ao plugin e às pastas. Uma nova subpasta de saída é criada por solicitação para preservar resultados anteriores.

O aplicativo não monitora nem detecta saídas de pastas nesta versão. A execução do plugin e o acompanhamento do resultado ficam no Claude/Premiere. O código antigo de monitoramento permanece isolado, sem observadores ativos no app.

Comandos preservados:

- Edição inicial: `/edição-cortes-fellipe3:edi--o-cortes-fellipe`
- Motion: `/motion-curtos-fellipe`
- Cortes: `/melhores-cortes-fellipe:melhores-cortes-fellipe`

Os prompts, listas, raiz dos projetos, destinos do projeto e preferência da bandeja são editáveis em **Configurações**. As configurações globais ficam em `%APPDATA%/4GamersMidiaHub/settings.json`. Remover uma opção de uma lista não altera classificações já salvas.

### Projetos, takes e prompts

- **Remover take** está disponível em cada take. Se houver mídias, o app pede confirmação e devolve os vínculos à lista **A classificar**, preservando os arquivos e seus nomes.
- **Fechar projeto** salva o estado, libera o projeto e retorna à tela inicial. **Remover dos recentes** retira somente o atalho da lista; não apaga a pasta.
- Em **Configurações → Prompts → Adicionar página de prompt**, crie um modelo para o Claude. Na aba criada, escolha a categoria, o uso (mídias dos takes ou vídeo exportado), o destino e o texto. **Gerenciar prompts** abre diretamente esse editor.
- Em **Categorias**, adicione ou renomeie os grupos exibidos em **Preparar no Claude**. Escolha a categoria de cada modelo no editor de prompts. Renomear uma categoria preserva seus vínculos.
- Para excluir, selecione uma categoria e clique em **Excluir categoria**. Confirme e, se houver prompts nela, escolha a categoria de destino. Nenhum prompt é apagado; a mudança só é aplicada ao salvar as configurações. A última categoria é mantida — crie outra antes de excluí-la.
- Arraste as abas principais, as seções das configurações e as abas dos prompts para mudar sua ordem. A ordem principal é salva imediatamente; nas configurações, use **Salvar configurações**. A ordem dos prompts também organiza os cards dentro de cada categoria.
- Em **Caminhos e variáveis**, edite ou adicione valores reutilizáveis. As variáveis `{biblioteca}`, `{exports_gerais}` e `{ferramentas}` já vêm com os caminhos informados. Dê dois cliques para editar, ou use **Selecionar pasta**. No editor de prompts, **Inserir variável** adiciona o marcador no cursor. Também é possível usar variáveis no destino, como `{exports_gerais}/Motion`. Os valores são substituídos ao preparar o pedido; cadastrar um caminho não move arquivos. Variáveis desconhecidas, duplicadas ou reservadas são recusadas.
- Para renomear qualquer página, edite **Nome da página** em sua aba. Para excluir, use **Excluir página de prompt** e confirme. As alterações e exclusões são aplicadas ao salvar; cancelar preserva as configurações anteriores. Prompts de todos os tipos aparecem na segunda aba, e os pedidos já preparados são preservados quando um modelo é excluído.
- **Volume SFX** controla os efeitos locais de botões, seleções, diálogos, remoção, confirmação, erro e notificações. O botão **Ouvir** permite testar; **0%** desliga os sons. Salve as configurações para manter a escolha. Fechar sem salvar restaura o volume anterior.

Os sete áudios originais ficam em [sfx](sfx), intactos. As cópias de reprodução ficam em [midiahub/assets/sfx](midiahub/assets/sfx): WAV pré-carregados, com transições suaves, margem de volume e reverberação curta. A reprodução usa pygame-ce/SDL em um processo separado, com 64 canais e buffer de 1024 amostras. Abrir janelas, salvar ou reorganizar takes não executa callbacks de áudio no processo da interface. Abrir um diálogo não acrescenta outro som; ações com feedback próprio não recebem o clique genérico adicional. Erros usam um diálogo próprio, sem acionar o alerta do Windows. O serviço de áudio termina ao sair do aplicativo.

`tools/build_ui_sounds.py` reconstrói as cópias tratadas quando os originais mudam. Esse processamento não roda no uso normal do app. `tools/verify_sfx.py` confere a leitura dos downloads originais sem reprodução.

## Segurança e recuperação

- Antes de tocar nos nomes, o Hub valida caminhos, nomes Windows, colisões sem diferenciar maiúsculas, disponibilidade e mudanças nos arquivos.
- Arquivos com indicadores Windows de conteúdo somente online não são abertos para baixar automaticamente. Disponibilize-os localmente pelo Nextcloud antes de continuar.
- A renomeação usa nomes temporários únicos e um diário persistente. A operação no Windows não substitui um destino existente.
- Se houver falha, o projeto apresenta **Recuperar renomeação**. A recuperação e o desfazer verificam identidade, tamanho e modificação; se houver alteração externa, interrompem sem sobrescrever.
- O estado é gravado atomicamente, com uma cópia anterior. Alterações externas no JSON bloqueiam gravações. Uma trava de arquivo impede duas instâncias locais de editar o mesmo projeto.
- A trava local não coordena dois computadores pelo Nextcloud. Use um projeto em um computador por vez e deixe a sincronização terminar antes de trocar de máquina.
- Um JSON corrompido não é restaurado silenciosamente. Preserve-o e recupere a cópia `project.backup.json` com o aplicativo fechado.
- Arquivos em `Exports` nunca disparam processamento. O usuário seleciona e confirma quais vídeos deseja usar.
- Fechar encerra o app por padrão. A opção de permanecer na bandeja é explícita; use **Sair** no menu da bandeja para encerrar o aplicativo.

## Versão Windows 1.0.0

A versão portátil fica em `dist/4GamersMidiaHub-1.0.0`. Abra `4GamersMidiaHub.exe` com dois cliques. Para copiar para outro local, leve a pasta inteira, incluindo `_internal` e o executável de áudio. O ZIP `dist/4GamersMidiaHub-1.0.0-Windows-x64.zip` contém essa pasta; extraia antes de abrir. Não é necessário instalar Python no computador de destino.

As preferências continuam em `%APPDATA%/4GamersMidiaHub/settings.json`, e os dados dos projetos permanecem nas próprias pastas. Feche o app, inclusive na bandeja, antes de trocar de versão. O pacote é portátil e não possui assinatura digital.

Para gerar novamente a partir do código:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\build-windows.ps1
```

O empacotamento inclui os assets e um executável independente para o serviço de áudio. A configuração está em [packaging/windows.spec](packaging/windows.spec).

## Validação

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe tools/verify_desktop.py
```

Os testes usam arquivos fictícios em pastas temporárias, nunca as mídias reais. A verificação desktop cria uma imagem temporária da interface e mede um processo isolado. Veja [VALIDACAO.md](VALIDACAO.md).

## Limites desta entrega

- Integração assistida: o Hub prepara texto e manifesto, sem enviar arquivos ou executar plugins. A integração automática Claude Code aguarda inspeção dos plugins reais, autenticação e teste de compatibilidade.
- Ainda falta validar uma saída real dos plugins e sua importação no Premiere, inclusive o suporte às subpastas por solicitação e aos formatos pedidos.
- Ainda falta testar volumes grandes, compartilhamentos, placeholders reais do Nextcloud e falhas de energia. As medições disponíveis são de um projeto fictício pequeno.
- Esta versão roda pelo ambiente Python; o executável independente com PyInstaller é a próxima etapa de distribuição. Antes de distribuir externamente, revisar o licenciamento PyQt6 (GPL/comercial) e das demais dependências.

Não há player, geração de miniaturas, processamento de vídeo, diarização ou uso de IA nas operações de organização.
