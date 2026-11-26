# 4GamersMidiaHub — Especificação para o Codex

## 1. Objetivo e contexto

Construir um aplicativo desktop Windows leve para organizar mídias por take, padronizar nomes, preparar solicitações para plugins existentes do Claude e acompanhar as etapas de edição no Adobe Premiere.

O usuário já criou a pasta do projeto **4GamersMidiaHub** no VS Code. Trabalhe nessa pasta: primeiro leia as instruções locais e examine os arquivos existentes. Preserve o trabalho existente e não crie outro projeto dentro dela sem necessidade.

Este documento planeja o aplicativo. Os plugins do Claude já existem e não devem ser recriados. Seu código e compatibilidade ainda não foram inspecionados.

Prioridades, nesta ordem:

1. Preservar arquivos e vínculos do projeto.
2. Interface compreensível, com poucos cliques.
3. Baixo consumo de RAM, CPU e GPU, inclusive durante uso do Premiere.
4. Código simples de manter com o Codex.
5. Economia de tokens: operações de arquivos e monitoramento não usam IA.

## 2. Tecnologia proposta

- Python.
- PyQt6 para interface desktop, diálogos de seleção e bandeja do Windows.
- Watchdog para observar alterações nas pastas relevantes.
- Biblioteca padrão para caminhos, JSON, cópia em fluxo e execução de processos.
- PyInstaller para empacotamento Windows, inicialmente no formato de pasta.
- Estado local por projeto em JSON, com versão de esquema e gravação atômica.
- Sem Electron, navegador embutido, servidor web, Docker ou banco de dados remoto.

Use versões estáveis compatíveis entre si, fixe as dependências após validar e registre instruções de instalação. A escolha de Python não garante consumo inferior a C#: medir o protótipo é parte da entrega. Antes de uma distribuição externa, revisar o licenciamento das dependências, incluindo PyQt6.

Não adicionar player de vídeo, prévias animadas, geração automática de miniaturas, transcrição local ou processamento de mídia pesado ao escopo inicial.

## 3. Estrutura real dos projetos de mídia

Pasta raiz inicial, editável nas configurações:

```text
C:\Users\4Gamers\Nextcloud\4Gamers\Midias\Projetos
```

Exemplos reais de pastas:

- `26-11-25_Ads`
- `26-11-19_Viral`
- `26-10-29_QuemSouEu`
- `26-10-27_RespostaRapida`
- `26-11-05_X1Sorte`

O padrão observado é **AA-MM-DD_Formato**. Não converter para ano de quatro dígitos, não exigir episódio e não renomear pastas existentes. Se houver sufixo de episódio em uma pasta antiga, preservá-lo sem criar um campo obrigatório de episódio.

Ao abrir o aplicativo:

1. Mostrar projetos recentes e a opção “Selecionar projeto”.
2. Permitir escolher uma pasta existente, inclusive fora da raiz padrão.
3. Usar o nome completo da pasta como nome do projeto.
4. Sugerir o perfil “Anúncios” quando o formato for Ads; nos demais casos, “Outros vídeos”. O usuário pode alterar.
5. Ler somente as pastas necessárias; não percorrer todo o Nextcloud.

Estrutura observada dentro do projeto:

| Pasta | Papel proposto |
| --- | --- |
| Midia | Arquivos originais a classificar e renomear |
| Midia/Proxies | Excluir da classificação e renomeação |
| CorteAuto | Saída proposta para a timeline inicial do plugin |
| Exports | Exportações do Premiere que o usuário selecionará para a segunda etapa |
| ClaudeMotion | Saída proposta para o plugin de motion |
| MelhoresCortes | Saída proposta para o plugin de cortes |
| Inserts | Preservar; não processar automaticamente |
| Thumbs | Preservar; não processar automaticamente |
| Adobe Premiere Pro Auto-Save | Preservar; não monitorar |
| Adobe Premiere Pro Captured and Generated | Preservar; não monitorar |

As funções de CorteAuto, Exports, ClaudeMotion e MelhoresCortes são configurações iniciais propostas, não contratos já confirmados dos plugins. Tornar os destinos editáveis.

Preservar arquivos de projeto Premiere e demais arquivos existentes. Não reorganizar a estrutura nem mover mídias por padrão: elas já estão em Midia.

## 4. Fluxo principal

1. Selecionar o projeto.
2. Classificar as mídias em takes.
3. Revisar os nomes propostos.
4. Aplicar a renomeação.
5. Preparar o prompt da edição inicial e acioná-lo no Claude pelo modo disponível.
6. Acompanhar CorteAuto e avisar quando surgir uma saída candidata.
7. Usuário importa a timeline no Premiere, revisa e exporta.
8. Usuário clica em **“Exportação concluída”**.
9. Selecionar os arquivos exportados e escolher “Motion” ou “Cortes”.
10. Revisar o segundo prompt e enviá-lo pelo modo disponível.
11. Acompanhar a pasta de saída e notificar.

**Um arquivo aparecer em Exports nunca autoriza o envio automático.** O botão “Exportação concluída” é a confirmação humana da etapa; a seleção e a revisão do envio vêm em seguida.

Não exigir que toda a primeira etapa tenha sido feita pelo aplicativo para permitir selecionar uma exportação já existente.

## 5. Interface

### Tela principal

- Topo: projeto atual, caminho, perfil “Anúncios / Outros vídeos”, “Trocar projeto” e “Configurações”.
- Centro: blocos horizontais de takes, empilhados verticalmente.
- Cada take ocupa a largura disponível; seus arquivos aparecem em linhas.
- Abaixo: botão “+ Adicionar Take”.
- Rodapé: contagem de mídias, pendências e ação principal da etapa.
- Área de etapas: “Organizar mídias”, “Edição inicial”, “Exportação”, “Motion / Cortes”.
- Status com texto além de cor.

Não construir um editor visual de fluxos nem uma timeline de vídeo.

### Bloco de take

Título: “Take 1”, “Take 2” etc.

Ações: “Selecionar mídias”, recolher/expandir e remover take vazio. Remover um vínculo da interface nunca apaga um arquivo do disco.

“Selecionar mídias” abre diretamente Midia e permite seleção múltipla. Não é necessário arrastar arquivos.

Cada linha mostra:

| Campo | Comportamento |
| --- | --- |
| Arquivo original | Nome preservado para referência |
| Tipo | Vídeo ou áudio, com ajuste manual quando necessário |
| Câmera | Lista editável; só para vídeo |
| Foco da câmera | Pessoa ou Geral; só para vídeo |
| Fonte do áudio | Lista editável |
| Foco do áudio | Lista de pessoas ou Geral |
| Nome final | Prévia gerada imediatamente |
| Ações | Retirar do take ou transferir para outro take |

O mesmo arquivo não pode pertencer a dois takes simultaneamente. Novos takes recebem o próximo número livre. Não renumerar takes existentes automaticamente ao remover outro.

Na abertura, arquivos cujo nome padronizado seja reconhecido podem preencher os takes automaticamente. Arquivos não reconhecidos aparecem em “Mídias não atribuídas”. A atribuição automática não renomeia nada.

Permitir ignorar arquivos explicitamente. Nomes como `AudioRuim-NaoUsar_...` devem aparecer como ignorados sugeridos, revisáveis, sem remoção física.

## 6. Padrão de nomes

### Vídeos

```text
Take{N}_{Camera}-{FocoCamera}_{FonteAudio}-{FocoAudio}_{NomeOriginal}{Extensao}
```

Exemplo:

```text
Take1_CameraCanonEosR3-Rodrigo_AudioCamera-Geral_MVI_2911.MP4
```

### Áudios separados

```text
Take{N}_{FonteAudio}-{FocoAudio}_{NomeOriginal}{Extensao}
```

Exemplo:

```text
Take1_AudioMicrofone-Rodrigo_Nova Gravação 543.m4a
```

Preservar a extensão real, mesmo que o Explorer esteja ocultando extensões. Separar extensão do nome antes de montar a prévia.

### Opções iniciais

| Lista | Valores iniciais |
| --- | --- |
| Câmeras | CameraCanonEosR3, CameraCelular |
| Pessoas / foco | Rodrigo, Marcos, Fellipe, Geral |
| Fontes de áudio | AudioCamera, AudioMicrofone, AudioCelular |

Configurações permitem adicionar, editar e desativar opções. Alterar uma opção global não renomeia arquivos nem modifica classificações já salvas sem ação explícita.

Padrões:

- Foco do áudio: **Geral**, inclusive quando ainda não há pessoa definida.
- Vídeo Canon: sugerir AudioCamera.
- Vídeo de celular: sugerir AudioCelular.
- Áudio separado: sugerir AudioMicrofone, com possibilidade de alteração.
- Foco da câmera desconhecido: Geral.
- O usuário pode marcar AudioMicrofone em um vídeo se esse for realmente o áudio captado.
- AudioMicrofone é a fonte preferencial para edição, mas o aplicativo não decide qualidade ouvindo o arquivo.
- Fonte e foco são metadados declarados pelo usuário; não inferir pessoas pelo conteúdo.

A padronização organiza candidatos à sincronização pelo take; não significa que o aplicativo sincroniza áudio e vídeo.

### Arquivos já nomeados

Reconhecer prefixos completos válidos e reaproveitar os campos existentes. Preservar todo o restante como nome original, inclusive espaços, acentos, hífens e underscores.

Prioridade para recuperar o nome original:

1. Mapeamento persistido pelo aplicativo.
2. Leitura conservadora de um padrão reconhecido.
3. Nome atual como origem, com revisão quando houver ambiguidade.

Nunca aplicar prefixos repetidamente. Renomear duas vezes sem mudar campos deve resultar em nenhuma alteração.

Se o nome original já tiver sido perdido, como em `Take4_AudioMicrofone-Rodrigo_`, sinalizar a pendência; não inventar o nome do dispositivo. Permitir informar manualmente um sufixo.

## 7. Renomeação segura

Antes de executar, mostrar uma única revisão “Nome atual → Nome final” e o botão “Aplicar nomes”.

Validar:

- Campos obrigatórios, take válido e nome original disponível.
- Caracteres e nomes reservados do Windows.
- Colisões sem distinguir maiúsculas de minúsculas.
- Comprimento e validade do caminho.
- Arquivo existente e acessível.
- Destino dentro da pasta de mídia autorizada.
- Nenhum arquivo de Proxies ou de outra etapa incluído.

Não sobrescrever arquivos. Conflitos devem ser resolvidos antes da execução.

Salvar um plano persistente antes de modificar os nomes. Usar nomes temporários únicos quando necessário para trocas de nomes. Registrar cada operação concluída e permitir recuperação após interrupção.

Oferecer “Desfazer última renomeação” apenas se os arquivos e destinos ainda permitirem a reversão sem sobrescrita.

**Vínculos no Premiere:** renomear mídias já importadas pode deixá-las offline. Mostrar esse aviso na revisão e pedir a confirmação da renomeação. O aplicativo não deve afirmar que atualiza automaticamente o arquivo .prproj. Preferir concluir os nomes antes da edição inicial.

## 8. Prompt da edição inicial

Modelo editável, salvo nas configurações e carregado conforme o perfil. Após gerar, permitir editar o texto antes de copiar ou enviar.

Variáveis mínimas:

- `{projeto}`: nome completo da pasta selecionada.
- `{pasta_projeto}`: caminho absoluto.
- `{pasta_midia}`: caminho absoluto de Midia.
- `{pasta_saida}`: destino configurado da timeline.
- `{manifesto}`: caminho do resumo de arquivos classificados.

Preservar o comando do plugin exatamente como fornecido, inclusive acentos. Não criar outro identificador.

### Perfil Anúncios

```text
/edição-cortes-fellipe3:edi--o-cortes-fellipe Vamos trabalhar na pasta "{projeto}", o nome do chat vai ser "Edição - {projeto}"

Cada take é um anúncio diferente. Se houver variações da mesma fala, pode fazer uma sequência diferente para cada uma. Identifique o que é erro, o que é apenas leitura do roteiro para decorar e o que é fala de verdade para criar as sequências.

As sequências precisam ser variações completas. Se uma variação alterar certas partes, mas não tiver as demais, complete com falas de outro momento do mesmo take. Não misture takes diferentes para completar um anúncio.

Use o pyannote para diarização para identificar os falantes para as trocas de câmera, se necessário.

Pasta completa do projeto: "{pasta_projeto}"
Mídias: "{pasta_midia}"
Saída da timeline: "{pasta_saida}"
Manifesto dos arquivos selecionados: "{manifesto}"
Use somente as mídias incluídas no manifesto. Preserve os arquivos de origem.
```

### Perfil Outros vídeos

```text
/edição-cortes-fellipe3:edi--o-cortes-fellipe Vamos trabalhar na pasta "{projeto}", o nome do chat vai ser "Edição - {projeto}"

Use o pyannote para diarização para identificar os falantes para as trocas de câmera, se necessário.

Pasta completa do projeto: "{pasta_projeto}"
Mídias: "{pasta_midia}"
Saída da timeline: "{pasta_saida}"
Manifesto dos arquivos selecionados: "{manifesto}"
Use somente as mídias incluídas no manifesto. Preserve os arquivos de origem.
```

O título do chat é uma solicitação no prompt, não uma garantia de renomeação pela integração.

Pyannote é uma instrução ao plugin existente. Não instalar nem executar diarização dentro do Hub por padrão; isso pode consumir recursos e exigir configuração própria.

## 9. Integração com Claude

Uso atual: Claude Desktop. O usuário aceita outra forma se ela melhorar o fluxo.

### Primeira entrega: modo assistido funcional

- Gerar prompt e manifesto com caminhos dos arquivos renomeados.
- Botões “Copiar prompt” e “Abrir pasta do projeto”.
- Orientar o usuário a colar no ambiente do Claude que tem acesso à pasta e ao plugin.
- A autorização de acesso a pastas deve ocorrer no próprio Claude, quando necessária.
- O Hub observa os resultados salvos no destino local.
- Se a saída for baixada manualmente, permitir “Selecionar timeline gerada”.

Não alegar que copiar caminhos envia os arquivos. Não presumir que um chat comum consegue ler o disco local ou analisar MP4 diretamente. O processamento depende das ferramentas do plugin.

### Evolução: execução automática

Criar um adaptador separado para Claude Code CLI, se o plugin for compatível.

Antes de ativar:

1. Inspecionar o plugin real e as dependências.
2. Validar que ele funciona no Claude Code e acessa as mídias necessárias.
3. Testar com um projeto pequeno.
4. Confirmar o formato de saída aceito pelo Premiere.
5. Mostrar indisponibilidade real se faltar autenticação, plugin ou ferramenta.

Executar processos com argumentos separados, sem interpolar caminhos em comandos de shell. Autenticação permanece nos mecanismos oficiais do Claude; não armazenar senhas no JSON do Hub.

Não automatizar cliques no Claude Desktop como integração principal. Não presumir que a API de mensagens executa plugins do Desktop.

Interface deve distinguir “Prompt preparado”, “Aguardando ação no Claude”, “Executando”, “Saída detectada” e “Falha”.

## 10. Saída inicial e Premiere

Observar a pasta CorteAuto configurada para o projeto ativo. Detectar novos arquivos e alterações relevantes após o início de uma solicitação; não notificar resultados antigos como novos.

O formato da timeline depende do plugin real. Não definir que qualquer XML, FCPXML ou JSON seja automaticamente importável. Validar a estrutura esperada após inspecionar uma saída real.

Notificação inicial: “Saída da edição detectada — revisar para importar no Premiere”.

Ações:

- “Abrir pasta”.
- “Selecionar resultado”.
- “Marcar como importado”.

Não importar automaticamente no Premiere na primeira versão. Gerar timeline não significa renderizar o vídeo.

## 11. Botão Exportação concluída

Botão sempre acessível para o projeto aberto.

Ao clicar:

1. Abrir um painel de arquivos da pasta Exports.
2. Permitir selecionar uma ou várias exportações e remover arquivos da seleção.
3. Mostrar nome, tamanho e data; não reproduzir vídeos automaticamente.
4. Verificar disponibilidade e sinais de gravação em andamento.
5. Escolher “Motion” ou “Cortes”.
6. Carregar o prompt correspondente, com edição.
7. Oferecer “Preparar no Claude” no modo assistido ou “Enviar ao Claude” no modo automático validado.

A confirmação do usuário é necessária mesmo que Watchdog já tenha detectado os arquivos.

### Segundo prompt

Os comandos e instruções dos plugins de motion/cortes ainda não foram fornecidos. Criar campos de configuração para cada um, sem inventar nomes de comandos.

Variáveis: projeto, pasta do projeto, arquivos selecionados, pasta de saída e instruções adicionais.

Se não houver prompt configurado, abrir o campo para preenchimento e salvamento. Não enviar texto vazio ou placeholders.

Destinos iniciais propostos:

- Motion → ClaudeMotion.
- Cortes → MelhoresCortes.

Permitir reprocessar deliberadamente uma exportação com outro prompt ou plugin. Alertar sobre execução anterior e preservar as saídas anteriores, usando identificador de execução ou subpasta quando compatível com o plugin.

## 12. Monitoramento, Nextcloud e consumo

- Monitorar apenas os destinos necessários do projeto ativo.
- Preferir o observador nativo do Watchdog; não usar polling de toda a árvore como padrão.
- Agrupar eventos repetidos do mesmo arquivo.
- Ignorar temporários, saídas do próprio manifesto e pastas excluídas.
- Verificar tamanho e data de modificação em intervalos limitados somente para candidatos.
- Estabilidade de tamanho não prova conclusão: na exportação, manter a confirmação humana; em saída automatizada, preferir sinal de conclusão do processo ou contrato do plugin.
- Tratar falhas e perda de eventos com uma reconciliação pontual da pasta observada.
- Reconciliar ao abrir o projeto ou retomar do modo suspenso; não enviar nada nessa reconciliação.
- Não executar tarefas pesadas no callback do observador ou na thread da interface.
- Executar trabalho em segundo plano com fila; atualizar a interface por sinais Qt.
- Não criar threads/processos ilimitados.
- CPU em espera deve ficar próxima de zero; medir e reportar, não prometer RAM sem teste.
- Sem processamento de vídeo em GPU pelo Hub.
- Separar medições do Hub das do Claude, Premiere e ferramentas de mídia.

Os projetos ficam no Nextcloud e podem conter placeholders somente online. Não presumir disponibilidade só porque o arquivo está listado. Se a operação exigir baixar o conteúdo, informar e aguardar disponibilidade; não marcar como processado antes disso.

Não renomear, excluir ou baixar em lote arquivos fora da seleção. Suportar erros de sincronização, bloqueios, mudanças externas e pasta temporariamente indisponível com mensagens claras.

Na bandeja: “Abrir”, “Pausar monitoramento” e “Sair”. Ao sair de verdade, encerrar observadores. Explicar o comportamento de minimizar para a bandeja na primeira utilização.

## 13. Persistência

Configurações globais em pasta apropriada do usuário:

- Raiz dos projetos.
- Câmeras, pessoas e fontes de áudio.
- Modelos de prompt.
- Destinos padrão.
- Preferências da bandeja e modo de integração.

Estado por projeto, em `.4gamersmidiahub/project.json`:

- Versão do esquema e identificador do projeto.
- Perfil de edição.
- Takes e referências relativas das mídias.
- Nomes originais, atuais e campos de classificação.
- Arquivos ignorados.
- Histórico de renomeações.
- Etapa atual.
- Execuções e saídas associadas.
- Exportações selecionadas.
- Configurações específicas de destinos.

Salvar por arquivo temporário e substituição atômica, mantendo recuperação da última versão válida. Usar caminhos relativos quando possível para permitir mover o projeto.

Impedir gravações simultâneas de duas instâncias do Hub no mesmo projeto. Detectar alterações externas de estado; não sobrescrever silenciosamente conflitos de sincronização.

Manifesto para o Claude: gerar um JSON compacto por execução com apenas arquivos incluídos, seus caminhos, take, câmera, focos e fonte de áudio. Não incluir logs, senhas ou histórico inteiro. Arquivo desconhecido ou ignorado não entra no manifesto.

## 14. Organização do código e etapas de implementação

Manter módulos pequenos com responsabilidades claras: interface, modelos, nomes, operações de arquivos, persistência, monitoramento, prompts e integração Claude. Evitar camadas e frameworks sem necessidade.

### Etapa 1 — Organização utilizável

Seleção de projeto, takes, seleção múltipla, listas configuráveis, leitura dos nomes existentes, prévia, renomeação segura e persistência.

### Etapa 2 — Fluxo assistido completo

Dois prompts iniciais, manifesto, cópia do prompt, monitoramento de CorteAuto, notificações, botão Exportação concluída e configuração de Motion/Cortes.

### Etapa 3 — Integração automática, se validada

Adaptador Claude Code, fila de execução, cancelamento, falhas, limites de contexto e associação das saídas à execução. O fluxo assistido permanece disponível.

### Etapa 4 — Empacotamento e medição

Executável Windows, instruções curtas, teste em máquina Windows e relatório de consumo ocioso e em operação.

Não entregar botões que simulem sucesso. Recursos ainda indisponíveis devem ser identificados claramente.

## 15. Critérios de aceitação

- Abrir `26-11-25_Ads` usa Midia e sugere perfil Anúncios.
- Take1/Take2 existentes são reconhecidos sem prefixos duplicados.
- Selecionar múltiplos arquivos associa todos ao take correto.
- Alterar campos atualiza a prévia sem tocar no disco.
- Um áudio separado não recebe campo de câmera no nome.
- Fonte/foco do áudio podem ser alterados independentemente da câmera.
- Proxies e arquivos ignorados não entram na renomeação ou no manifesto.
- Nomes com espaços, acentos e extensão preservada funcionam.
- Colisões, arquivos bloqueados e falha no meio do lote não causam sobrescrita ou perda silenciosa.
- Reiniciar restaura a classificação; executar novamente não duplica nomes nem tarefas.
- O prompt usa o nome real do projeto e preserva o comando fornecido.
- Exports receber um arquivo não inicia envio.
- Exportação concluída permite selecionar somente as versões desejadas.
- Sem segundo prompt configurado, o aplicativo solicita o texto.
- Alteração externa e eventos repetidos não geram notificações intermináveis.
- Arquivo online no Nextcloud não é tratado como disponível sem verificação.
- Interface continua responsiva em operações de disco.
- Consumo ocioso e durante operação é medido em Windows.
- Uma saída real do plugin é importada no Premiere para validar a integração; sem esse teste, registrar a pendência.

## 16. Instrução final ao Codex

Comece inspecionando a pasta 4GamersMidiaHub já aberta e implemente a Etapa 1. Use esta especificação como referência principal. Teste operações de arquivos com cópias temporárias, nunca com as mídias reais do usuário.

Prossiga com o modo assistido da Etapa 2 sem depender de uma integração não comprovada. Antes da Etapa 3, solicite o plugin ou informações indispensáveis que ainda faltarem. Não substitua o fluxo solicitado por um editor de vídeo, não recrie plugins existentes e não implemente uma aplicação web.

### Referências técnicas consultadas

- Watchdog: https://python-watchdog.readthedocs.io/en/stable/api/observers.html
- PyQt: https://www.riverbankcomputing.com/software/
- Claude Code programático: https://code.claude.com/docs/en/headless
- Plugins Claude Code: https://code.claude.com/docs/en/plugins/overview
- Uploads no chat Claude: https://support.claude.com/en/articles/8241126-upload-files-to-claude

