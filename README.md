# CRM de Orçamentos e Propostas

Aplicativo local em Python e Flask. A interface de login já está disponível. Cadastros, orçamentos e PDF serão adicionados nas próximas fases.

## Preparar no Windows

Abra o PowerShell na pasta do projeto e execute:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Na primeira execução, o aplicativo cria `config.py` com uma senha aleatória para `admin` e uma chave de sessão. Abra esse arquivo para consultar a senha. Ele também cria `crm.sqlite3` com as tabelas e o administrador. Ambos ficam somente neste computador e são excluídos dos commits pelo `.gitignore`.

O navegador abre automaticamente na tela de login. Entre com `admin` e a senha de `config.py`. Se preferir abrir o navegador manualmente, altere `AUTO_OPEN_BROWSER` para `False` nesse arquivo. Para encerrar, volte à janela do terminal e pressione Ctrl+C.

Depois de ativar o ambiente virtual, você pode iniciar o aplicativo com `python app.py`. O sistema atende somente conexões do próprio computador e não usa o modo de depuração.

## Verificação

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

SQLite faz parte da biblioteca padrão do Python. Git é um programa separado e não consta do `requirements.txt`. O estilo usa Tailwind via CDN e precisa de internet para carregar.
