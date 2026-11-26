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
5. Na aba **Edição / Premiere**, prepare o prompt e copie para o Claude que possui o plugin e acesso às pastas. O manifesto contém apenas mídias atribuídas e não ignoradas.
6. Revise a saída detectada. Se necessário, selecione uma timeline recebida manualmente. A importação no Premiere é manual.
7. Quando o Premiere terminar de renderizar, clique em **Exportação concluída**. Selecione os vídeos, escolha Motion ou Cortes e o formato 16:9, 9:16 ou ambos. Motion permite vídeo inteiro ou elementos específicos; neste último caso, descreva os elementos.
8. Revise o prompt e copie para o Claude. Uma nova subpasta de saída é criada por solicitação para preservar resultados anteriores.

Comandos preservados:

- Edição inicial: `/edição-cortes-fellipe3:edi--o-cortes-fellipe`
- Motion: `/motion-curtos-fellipe`
- Cortes: `/melhores-cortes-fellipe:melhores-cortes-fellipe`

Os prompts, listas, raiz dos projetos, destinos do projeto e preferência da bandeja são editáveis em **Configurações**. As configurações globais ficam em `%APPDATA%/4GamersMidiaHub/settings.json`. Remover uma opção de uma lista não altera classificações já salvas.

### Projetos, takes e prompts

- **Remover take** está disponível em cada take. Se houver mídias, o app pede confirmação e devolve os vínculos à lista **A classificar**, preservando os arquivos e seus nomes.
- **Fechar projeto** salva o estado, encerra o monitoramento e retorna à tela inicial. **Remover dos recentes** retira somente o atalho da lista; não apaga a pasta.
- Em **Configurações → Geral → Adicionar página de prompt**, crie um novo modelo para o Claude. Na aba criada, escolha o uso (mídias dos takes ou vídeo exportado), o destino e o texto.
- Para renomear qualquer página, edite **Nome da página** em sua aba. As referências internas e os comandos existentes são preservados. Novas páginas de edição aparecem no perfil do projeto; páginas pós-render aparecem na seleção de exportações.
- **Volume SFX** controla os efeitos locais de botões, seleções, diálogos, remoção, confirmação, erro e notificações. O botão **Ouvir** permite testar; **0%** desliga os sons. Salve as configurações para manter a escolha. Fechar sem salvar restaura o volume anterior.

Os sete arquivos de áudio usados ficam em [sfx](sfx). O aplicativo usa um único player, sem acumular sons sobrepostos. A compatibilidade dos formatos pode ser conferida sem reprodução com `tools/verify_sfx.py`.

## Segurança e recuperação

- Antes de tocar nos nomes, o Hub valida caminhos, nomes Windows, colisões sem diferenciar maiúsculas, disponibilidade e mudanças nos arquivos.
- Arquivos com indicadores Windows de conteúdo somente online não são abertos para baixar automaticamente. Disponibilize-os localmente pelo Nextcloud antes de continuar.
- A renomeação usa nomes temporários únicos e um diário persistente. A operação no Windows não substitui um destino existente.
- Se houver falha, o projeto apresenta **Recuperar renomeação**. A recuperação e o desfazer verificam identidade, tamanho e modificação; se houver alteração externa, interrompem sem sobrescrever.
- O estado é gravado atomicamente, com uma cópia anterior. Alterações externas no JSON bloqueiam gravações. Uma trava de arquivo impede duas instâncias locais de editar o mesmo projeto.
- A trava local não coordena dois computadores pelo Nextcloud. Use um projeto em um computador por vez e deixe a sincronização terminar antes de trocar de máquina.
- Um JSON corrompido não é restaurado silenciosamente. Preserve-o e recupere a cópia `project.backup.json` com o aplicativo fechado.
- O monitor observa somente as subpastas das solicitações preparadas. Arquivos em `Exports` nunca disparam processamento. Estabilidade é apenas um sinal de saída candidata, não prova de conclusão ou compatibilidade com Premiere.
- Fechar encerra o app por padrão. A opção de permanecer na bandeja é explícita; use **Sair** no menu da bandeja para encerrar também os observadores.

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
- O monitor observa arquivos no primeiro nível de cada pasta de execução. Resultados em subpastas internas do plugin podem ser selecionados manualmente. O projeto é reconciliado ao reabrir; retomada após suspensão precisa de validação no uso real.
- Ainda falta testar volumes grandes, compartilhamentos, placeholders reais do Nextcloud e falhas de energia. As medições disponíveis são de um projeto fictício pequeno.
- Esta versão roda pelo ambiente Python; o executável independente com PyInstaller é a próxima etapa de distribuição. Antes de distribuir externamente, revisar o licenciamento PyQt6 (GPL/comercial) e das demais dependências.

Não há player, geração de miniaturas, processamento de vídeo, diarização ou uso de IA nas operações de organização.
