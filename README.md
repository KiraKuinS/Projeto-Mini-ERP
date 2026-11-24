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
│   └── vendas.py                  # validações, transação de venda e cadastro de clientes
├── sql/
│   ├── 01_schema.sql              # criação das tabelas e relacionamentos
│   ├── 02_dados_teste.sql         # clientes e produtos fictícios
│   ├── ESTOQUE_CRITICO.sql        # produtos com estoque baixo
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
python -c "import sqlite3; c = sqlite3.connect('sql/mini_erp.db'); c.executescript(open('sql/01_schema.sql', encoding='utf-8').read())"
python -c "import sqlite3; c = sqlite3.connect('sql/mini_erp.db'); c.executescript(open('sql/02_dados_teste.sql', encoding='utf-8').read())"
```

Para testar uma venda, edite a linha dentro do bloco `if __name__ == "__main__":` no final de `src/vendas.py` e execute:

```bash
python src/vendas.py
```

Os relatórios podem ser abertos no DB Browser for SQLite, ou executados com o `sqlite3`.

## Exemplo

```python
realizar_venda(1, 3, 2)     # (True, 'Venda realizada com sucesso')
realizar_venda(1, 3, 100)   # (False, 'Estoque insuficiente')
realizar_venda(1, 999, 1)   # (False, 'Produto não encontrado!')
```

## Limitações e próximos passos

- [ ] Venda com vários itens (hoje cada venda tem um item).
- [ ] Validar o cliente em `validar_venda`, para devolver "Cliente não encontrado" em vez de uma mensagem genérica.
- [ ] Estoque mínimo por produto (hoje o limite está fixo na consulta).
- [ ] Testes automatizados.
- [ ] Interface simples para o operador.
- [ ] Tradução da lógica de venda para ADVPL / TL++ (TOTVS Protheus).

## Tecnologias

Python 3, SQLite, SQL (JOIN, GROUP BY, SUM, ORDER BY), Git e GitHub.