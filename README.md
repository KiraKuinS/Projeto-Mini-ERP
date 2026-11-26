# Mini-ERP: Cadastro, Vendas e Estoque

Projeto de estudo que simula o núcleo de um ERP comercial: cadastro de clientes e produtos, venda com baixa automática de estoque e relatórios gerenciais em SQL. Feito em **Python** e **SQLite**, com foco em integridade dos dados e em regras de negócio.

## Funcionalidades

- **Clientes:** cadastro com CPF/CNPJ único. Um cadastro duplicado é recusado com tratamento de erro.
- **Validação de venda:** antes de gravar, confere se o produto existe, se a quantidade é válida e se há estoque suficiente, e devolve uma mensagem clara.
- **Venda com transação:** registra a venda, o item e a baixa de estoque juntos. Se qualquer passo falhar, nada é gravado (`commit` / `rollback`).
- **Relatórios em SQL:** faturamento por dia, faturamento por produto e alerta de estoque crítico.

## Regras de negócio

1. A venda só é aprovada se o estoque for maior ou igual à quantidade pedida.
2. Aprovada: grava em `Vendas` e `Itens_Venda` e dá baixa automática no estoque.
3. Reprovada: devolve uma mensagem de erro e **não altera nenhum dado**.

O preço vem do cadastro do produto, e não é digitado pelo operador. O preço unitário fica gravado no item, para preservar o histórico mesmo que o preço mude depois.

## Modelo de dados

```mermaid
erDiagram
    Clientes ||--o{ Vendas : realiza
    Vendas ||--o{ Itens_Venda : contem
    Produtos ||--o{ Itens_Venda : aparece_em
```

## Estrutura do repositório

```text
Projeto-Mini-ERP/
├── src/
│   ├── vendas.py                  # validações, transação de venda e cadastro de clientes
│   ├── interface.py               # interface simples de linha de comando para o operador
│   └── advpl_venda.prw            # tradução da lógica de venda para ADVPL/TL++ (TOTVS Protheus)
├── tests/
│   └── test_vendas.py             # testes automatizados (unittest)
├── sql/
│   ├── criar_banco.sql            # criação das tabelas e relacionamentos (com estoque_minimo)
│   ├── ESTOQUE_CRITICO.sql        # produtos com estoque baixo (usa estoque_minimo por produto)
│   ├── FATURAMENTO_DIA.sql        # faturamento agrupado por dia
│   └── FATURAMENTO_PRODUTO.sql    # faturamento por produto (JOIN, GROUP BY)
├── .gitignore
├── IDEA_MELHORIAS.txt
└── README.md
```

O arquivo `.db` não é versionado. Ele é recriado a partir dos scripts `.sql`.

## Como executar

Requisito: Python 3 (o módulo `sqlite3` já vem incluído).

```bash
git clone https://github.com/KiraKuinS/Projeto-Mini-ERP.git
cd Projeto-Mini-ERP
```

Crie o banco (rode sempre a partir da raiz do projeto):

```bash
python -c "import sqlite3; c = sqlite3.connect('sql/mini_erp.db'); c.executescript(open('sql/criar_banco.sql', encoding='utf-8').read())"
```

Para testar uma venda, edite a linha dentro do bloco `if __name__ == "__main__":` no final de `src/vendas.py` e execute:

```bash
python src/vendas.py
```

Para usar a interface interativa do operador:

```bash
python src/interface.py
```

Para rodar os testes automatizados:

```bash
python -m unittest tests.test_vendas -v
```

Os relatórios podem ser abertos no DB Browser for SQLite, ou executados com o `sqlite3`.

## Exemplo

```python
realizar_venda(1, [(3, 2)])          # (True, 'Venda realizada com sucesso')
realizar_venda(1, [(3, 2), (5, 1)])  # (True, 'Venda com vários itens')
realizar_venda(1, [(3, 100)])        # (False, 'Estoque insuficiente...')
realizar_venda(999, [(3, 1)])        # (False, 'Cliente não encontrado!')
realizar_venda(1, [(999, 1)])        # (False, 'Produto não encontrado! (ID: 999)')
```

## Limitações e próximos passos

### ✅ Implementado

- **Venda com vários itens** — `realizar_venda()` agora aceita uma lista de itens `[(produto_id, quantidade), ...]` e registra todos em uma única transação.
- **Validação de cliente** — `validar_venda()` recebe `cliente_id` e retorna `"Cliente não encontrado!"` quando o cliente não existe.
- **Estoque mínimo por produto** — coluna `estoque_minimo` adicionada à tabela `Produtos`. A consulta `ESTOQUE_CRITICO.sql` compara `quantidade_estoque <= estoque_minimo` em vez de usar um valor fixo.
- **Testes automatizados** — `tests/test_vendas.py` com 16 testes cobrindo validações, transações, cadastro e regras de negócio.
- **Interface simples para o operador** — `src/interface.py` com menu interativo de linha de comando, CPF/CNPJ formatado automaticamente e sistema de nota fiscal.
- **Tradução para ADVPL/TL++** — `src/advpl_venda.prw` com a lógica de venda equivalente para TOTVS Protheus.

### 🔄 Em aberto / sugestões futuras

- Relatórios gerenciais executáveis diretamente do Python (não apenas scripts `.sql`).
- Exportação de relatórios para CSV/Excel.
- Integração com módulo financeiro (contas a receber/pagar).

## Novas funcionalidades da interface

### CPF/CNPJ formatado automaticamente
Na opção **Listar clientes**, os documentos são exibidos com máscara automática:
- CPF: `123.456.789-00`
- CNPJ: `12.345.678/0001-90`

### Sistema de Nota Fiscal
Após realizar uma venda, o operador pode emitir a nota fiscal do estabelecimento para o cliente:

- **Emissão de nota fiscal** — gera número da nota, chave de acesso (44 dígitos) e registra na tabela `NotaFiscal`
- **Documento fiscal formatado** — exibe dados do estabelecimento, dados do cliente (com CPF/CNPJ formatado), itens com quantidades, preços unitários e subtotais, e valor total
- **Consulta por cliente** — lista todas as vendas de um cliente com status da nota fiscal (Emitida/Pendente)

A nota fiscal fica vinculada à venda através da tabela `NotaFiscal` e não pode ser emitida duas vezes para a mesma venda.

## Tecnologias

Python 3, SQLite, SQL (JOIN, GROUP BY, SUM, ORDER BY), Git e GitHub.