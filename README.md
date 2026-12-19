# CRM de Orçamentos e Propostas

Aplicativo local em Python e Flask. Login, cadastros e orçamentos já estão disponíveis. A geração de PDF será adicionada na próxima fase.

## Preparar no Windows

Abra o PowerShell na pasta do projeto e execute:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Na primeira execução, o aplicativo cria `config.py` com uma senha aleatória para `admin` e uma chave de sessão. Abra esse arquivo para consultar a senha. Ele também cria `crm.sqlite3` com as tabelas e o administrador. Ambos ficam somente neste computador e são excluídos dos commits pelo `.gitignore`.

O navegador abre automaticamente na tela de login. Entre com `admin` e a senha de `config.py`. Se preferir abrir o navegador manualmente, altere `AUTO_OPEN_BROWSER` para `False` nesse arquivo. Para encerrar, volte à janela do terminal e pressione Ctrl+C.

Depois de entrar, use o menu lateral para cadastrar clientes e produtos ou serviços. Pesquise clientes pelo nome na página de clientes. Para excluir um cadastro, clique em **Excluir** e confirme. Registros associados a orçamentos não podem ser excluídos, preservando o histórico. Os preços são informados em reais com vírgula ou ponto para os centavos, sem separador de milhar.

Para criar uma proposta, clique em **Novo orçamento**, selecione o cliente e adicione um ou mais itens com quantidades inteiras positivas. O total aparece na tela e é recalculado pelo servidor ao salvar. O orçamento começa com status **Enviado**; na página de detalhes você pode alterá-lo para **Aprovado** ou **Recusado**. O histórico de cada cliente fica acessível na lista de clientes. Após atualizar o código, reinicie o aplicativo para carregar as novas rotas e telas.

Depois de ativar o ambiente virtual, você pode iniciar o aplicativo com `python app.py`. O sistema atende somente conexões do próprio computador e não usa o modo de depuração.

## Verificação

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

SQLite faz parte da biblioteca padrão do Python. Git é um programa separado e não consta do `requirements.txt`. O estilo usa Tailwind via CDN e precisa de internet para carregar.
