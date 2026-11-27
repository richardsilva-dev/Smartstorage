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
