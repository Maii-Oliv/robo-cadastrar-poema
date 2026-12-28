# Robô de Cadastro Literário (Poemas e Livros)

Automação em **Python + Playwright** criada para ler poemas e rascunhos de livros arquivados localmente e cadastrá-los automaticamente como rascunho no Ateliê do projeto **Frente e Verso**, prontos para passar pelo revisor literário.

## O que o projeto faz

- **Conversão automática para `.txt`** (`converter_para_txt.py`): converte arquivos `.docx` (Word) e `.pdf` das pastas `Poemas/` e `Livros/` para `.txt`, preservando quebras de linha e pontuação — **sem apagar nem alterar os arquivos originais**.
- **Leitura direta da pasta de escritos** (`leitor_poemas.py`): lê todos os `.txt` usando o **nome do arquivo como título** e o conteúdo como texto, com suporte a UTF-8 e fallback para Windows-1252.
- **Cadastro automatizado no navegador** (`robo.py`):
  - Abre o Chromium maximizado e aguarda o login manual com segurança (sem armazenar senhas).
  - Permite escolher se deseja cadastrar **só poemas**, **só livros** ou **ambos**.
  - Cadastra **poemas** pelo modal `+ Novo poema` e **livros** criando a obra em `+ Novo livro` + o texto no editor de `+ Capítulo`, tudo salvo como **rascunho**.
  - Digita o conteúdo em tempo real na tela (velocidade configurável no topo do `robo.py`).
  - Mantém um histórico local (`dados/cadastrados.json`, ignorado pelo Git) para evitar envios duplicados, perguntando se deseja pular itens já enviados ou recadastrar.

## Tecnologias utilizadas

- [Python 3](https://www.python.org/)
- [Playwright](https://playwright.dev/python/) (automação do navegador Chromium)
- [python-docx](https://python-docx.readthedocs.io/) (extração de texto de arquivos `.docx`)
- [pypdf](https://pypdf.readthedocs.io/) (extração de texto de arquivos `.pdf`)

## Estrutura esperada da pasta de escritos

Organize seus arquivos em uma pasta no seu computador com duas subpastas:

```text
Sua-Pasta-de-Escritos/
├── Poemas/
│   ├── Meu primeiro poema.docx
│   └── Outro poema.txt
└── Livros/
    ├── Meu livro.pdf
    └── Rascunho.txt
```

## Como instalar e usar

### 1. Clonar e criar o ambiente virtual

```powershell
git clone <url-do-seu-repositorio>
cd robo-cadastrar-poema
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\playwright.exe install chromium
```

### 2. Configurar o `.env`

Copie o arquivo `.env.example` para `.env` e informe o caminho da sua pasta de escritos:

```env
PASTA_ESCRITOS=C:\caminho\para\sua\pasta-de-escritos
URL_ATELIE=http://localhost:3000/atelie
```

### 3. Converter `.docx` e `.pdf` para `.txt` (opcional)

Se seus textos estiverem em Word ou PDF, rode o conversor uma vez para gerar os `.txt` ao lado dos originais:

```powershell
.\.venv\Scripts\python.exe converter_para_txt.py
```

Você pode revisar ou renomear os arquivos `.txt` antes de rodar o robô (o nome do arquivo será usado como título no site).

### 4. Executar o robô

Com o servidor do **Frente e Verso** rodando localmente:

```powershell
.\.venv\Scripts\python.exe robo.py
```

1. Escolha no terminal se quer cadastrar poemas, livros ou ambos.
2. Faça login no navegador que abrir.
3. Aperte `ENTER` no terminal e acompanhe o robô cadastrando os rascunhos.

## Privacidade e segurança

- O arquivo `.env` (com o caminho local da sua pasta) e o `dados/cadastrados.json` (histórico dos seus títulos) estão no `.gitignore` e **não** são enviados para o GitHub.
- O login no site é feito manualmente por você no navegador; nenhuma credencial fica salva no código.
