# CRM de Orçamentos e Propostas

Aplicativo local em Python e Flask. Esta é a Fase 1: estrutura, configuração e banco SQLite. Login, cadastros, orçamentos e PDF serão adicionados nas fases seguintes.

## Preparar no Windows

Abra o PowerShell na pasta do projeto e execute:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Na primeira execução, o aplicativo cria `config.py` com uma senha aleatória para `admin` e uma chave de sessão. Abra esse arquivo para consultar a senha. Ele também cria `crm.sqlite3` com as tabelas e o administrador. Ambos ficam somente neste computador e são excluídos dos commits pelo `.gitignore`.

Depois de preparar o ambiente virtual, é possível ativá-lo e usar `python app.py`. Para encerrar, volte à janela do terminal e pressione Ctrl+C. A tela de login e a abertura automática do navegador serão implementadas na Fase 2.

## Verificação da Fase 1

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

SQLite faz parte da biblioteca padrão do Python. Git é um programa separado e não consta do `requirements.txt`.
