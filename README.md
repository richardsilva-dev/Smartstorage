# SmartStorage

Aplicativo de código aberto para monitorar o espaço livre do computador e copiar arquivos de pastas autorizadas para um disco externo quando o espaço cair abaixo de um limite configurável.

## Recursos

- Interface gráfica em português, feita com Tkinter (sem dependências extras de interface).
- Limite configurável em GB e intervalo de 1 a 30 dias.
- Pastas de origem e destino escolhidas pelo usuário.
- Verificação de integridade SHA-256.
- Exclusão dos originais opcional e desativada por padrão.
- Agendamento pelo Windows Task Scheduler.
- Histórico local; nenhum dado é enviado para servidores.

## Requisitos

Windows 10/11 e Python 3.10 ou superior.

## Instalação e execução

Clone ou baixe este repositório. Abra o terminal na pasta do projeto e execute:

```powershell
python -m smartstorage
```

O aplicativo usa apenas bibliotecas incluídas no Python. Na primeira abertura, adicione as pastas que autoriza a processar, escolha uma pasta no SSD externo, defina o limite e a frequência e clique em **Salvar e ativar**.

A tarefa automática é executada às 09:00 no intervalo configurado. O computador precisa estar ligado. Para executar manualmente:

```powershell
python -m smartstorage --run-once
```

## Segurança

O aplicativo só percorre pastas explicitamente autorizadas e não segue links simbólicos. Cada arquivo é copiado e comparado por SHA-256. O original só é removido quando a opção correspondente estiver marcada e a cópia tiver sido verificada. Essa opção vem desativada.

Comece testando com arquivos não importantes. O SmartStorage é uma ferramenta de organização, não substitui backups. Se o SSD estiver desconectado, a execução registra erro e não tenta gravar em outro destino.

Configurações e logs ficam em `%APPDATA%\SmartStorage`.

## Licença

MIT.

## Desenvolvimento com IA e estado do projeto

**Transparência sobre a autoria:** o SmartStorage foi desenvolvido com participação substancial de ferramentas de inteligência artificial. A implementação e parte relevante da documentação foram geradas e refinadas iterativamente por IA; o mantenedor não escreveu sozinho, manualmente, toda a base de código. Sua participação envolveu definir o problema e o comportamento esperado, fornecer requisitos e restrições, orientar o desenvolvimento por prompts, revisar as respostas e solicitar correções e verificações.

O trabalho foi dividido em tarefas específicas. As instruções forneciam contexto do projeto, funcionalidades esperadas, limites de segurança, critérios de aceitação e cenários de teste. As implementações eram então revisadas e ajustadas de acordo com verificações e resultados disponíveis. Entre os requisitos documentados estão o processamento apenas de pastas autorizadas, a verificação de integridade por SHA-256 e a exclusão de arquivos originais desativada por padrão.

Não foi preservado um histórico completo e auditável dos prompts em sua redação literal. Esta seção descreve o método de trabalho e as categorias de instruções utilizadas, sem inventar transcrições de prompts que não foram arquivadas.

**Estado:** o projeto está incompleto e deve ser considerado experimental. A documentação descreve o comportamento pretendido e os recursos implementados até o momento, mas não representa uma certificação de segurança nem substitui testes independentes com dados não importantes antes de qualquer uso real.

**Continuidade e licença:** o repositório está disponível sob a licença MIT já incluída. Qualquer pessoa pode estudar, utilizar, modificar, distribuir ou continuar o projeto de acordo com os termos dessa licença e as licenças de eventuais dependências. Contribuições, auditorias e melhorias são bem-vindas.
