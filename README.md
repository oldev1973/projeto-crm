# CRM de Orçamentos e Propostas

Aplicativo local para cadastrar clientes, produtos e serviços, criar orçamentos e baixar propostas em PDF. Usa Python, Flask, SQLite, Tailwind CSS e ReportLab. Não precisa de hospedagem.

## Instalar e iniciar no Windows

1. Abra o PowerShell na pasta do projeto `crm-orcamentos`.
2. Prepare o ambiente e instale as dependências:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

3. Inicie o aplicativo:

```powershell
.\.venv\Scripts\python.exe app.py
```

Depois de ativar a venv com `.\.venv\Scripts\Activate.ps1`, você também pode iniciar com `python app.py`. O navegador abre a tela de login automaticamente. Se não abrir, use o navegador do computador e digite `http://127.0.0.1:5000` na barra de endereços.

Na primeira execução, o aplicativo cria `config.py` e `crm.sqlite3`. Abra `config.py` para consultar a senha aleatória do usuário `admin`. A chave de sessão e a senha inicial ficam nesse arquivo local; a senha é salva como hash no banco. Alterar `ADMIN_PASSWORD` depois que o banco foi criado não troca a senha existente.

Para encerrar, volte à janela do PowerShell onde o aplicativo está rodando e pressione **Ctrl+C**. Fechar apenas a aba do navegador não encerra o aplicativo. Se atualizar os arquivos do projeto, encerre e inicie novamente para carregar a nova versão. O servidor aceita conexões somente do próprio computador e executa sem depuração.

## Usar o CRM

Entre com `admin` e a senha de `config.py`. No menu lateral:

- **Clientes:** cadastre nome, e-mail, telefone, empresa e observações; pesquise por nome, edite ou exclua.
- **Produtos e serviços:** cadastre nome, descrição e preço unitário. Informe o preço em reais, como `150,00`, sem separador de milhar.
- **Orçamentos:** escolha um cliente, adicione itens e quantidades, confira o total e salve. O servidor recalcula o total com os preços cadastrados. A proposta começa como **Enviado**; nos detalhes você pode mudar para **Aprovado** ou **Recusado**.
- **PDF:** abra os detalhes de um orçamento e clique em **Gerar PDF**. O arquivo baixado recebe o nome `orcamento-[id].pdf`. O histórico de cada cliente fica na página de clientes.

Os orçamentos guardam os dados do cliente, descrições e preços no momento da criação. Alterações posteriores nos cadastros não modificam propostas antigas. Clientes e produtos vinculados a orçamentos não podem ser excluídos. Os itens de um orçamento salvo não podem ser editados nesta versão.

## Personalizar empresa e logotipo

Edite os campos `COMPANY_NAME`, `COMPANY_EMAIL`, `COMPANY_PHONE` e `COMPANY_ADDRESS` em `config.py`. Para usar seu logotipo no PDF, coloque um PNG ou JPEG na pasta `static` e defina, por exemplo, `COMPANY_LOGO = "static/logo.png"`. Se o caminho estiver vazio ou a imagem não puder ser aberta, o PDF usa a marca padrão com a inicial da empresa. Reinicie o aplicativo após mudar a configuração.

`config.py` contém credenciais e não deve ser compartilhado. `config.example.py` é um modelo público sem senha real. O visual do aplicativo usa Tailwind via CDN e precisa de internet para carregar o estilo.

## Backup e cópia para outra pessoa

Para fazer backup dos seus dados, encerre o aplicativo e copie **juntos** `crm.sqlite3` e `config.py` para um local privado. Para restaurar, coloque os dois arquivos na pasta do projeto antes de iniciar. O banco contém os clientes e orçamentos; `config.py` contém a chave e as credenciais locais.

A cópia distribuível entrega apenas código e documentação. Ela não inclui `config.py`, banco de dados, ambiente virtual nem arquivos PDF gerados. Cada pessoa deve extrair sua própria cópia e seguir as instruções de instalação; o aplicativo criará uma configuração e um banco novos para ela.

## Verificar o projeto

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

SQLite faz parte da biblioteca padrão do Python. Git é um programa separado e não consta do `requirements.txt`. O PDF é gerado com ReportLab; `pypdf` é usado pelos testes para ler e verificar o resultado.
