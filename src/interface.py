"""
Interface simples de linha de comando para o operador do Mini-ERP.

Permite cadastrar clientes, realizar vendas (com um ou mais itens), emitir
notas fiscais e consultar vendas por cliente.
Toda a lógica de negócio permanece em src/vendas.py; este arquivo apenas
coleta entradas do usuário e exibe saídas formatadas.
"""

import sqlite3
from vendas import (
    realizar_venda,
    cadastrar_cliente,
    buscar_produto,
    buscar_cliente,
    buscar_vendas_cliente,
    emitir_nota_fiscal,
    obter_dados_nota_fiscal,
)

DB_PATH = "sql/mini_erp.db"


# ============================================================================
# Utilitários de formatação
# ============================================================================

def formatar_cpf_cnpj(valor):
    """
    Formata automaticamente CPF ou CNPJ para exibição.

    CPF:  000.000.000-00
    CNPJ: 00.000.000/0000-00

    Args:
        valor: string com apenas números do CPF/CNPJ

    Returns:
        String formatada com máscara, ou o próprio valor se não conseguir formatar.
    """
    numeros = "".join(filter(str.isdigit, str(valor)))

    if len(numeros) == 11:
        return f"{numeros[0:3]}.{numeros[3:6]}.{numeros[6:9]}-{numeros[9:11]}"
    elif len(numeros) == 14:
        return f"{numeros[0:2]}.{numeros[2:5]}.{numeros[5:8]}/{numeros[8:12]}-{numeros[12:14]}"
    else:
        return numeros


# ============================================================================
# Listagens
# ============================================================================

def listar_produtos():
    """Exibe todos os produtos cadastrados com preço e estoque."""
    conexao = sqlite3.connect(DB_PATH)
    cursor = conexao.cursor()
    cursor.execute("SELECT id, descricao, preco, quantidade_estoque FROM Produtos ORDER BY id")
    produtos = cursor.fetchall()
    conexao.close()

    print("\n=== Produtos Disponíveis ===")
    print(f"{'ID':<5} {'Descrição':<30} {'Preço':<10} {'Estoque':<8}")
    print("-" * 55)
    for p in produtos:
        print(f"{p[0]:<5} {p[1]:<30} R$ {p[2]:<9.2f} {p[3]:<8}")
    print()


def listar_clientes():
    """Exibe todos os clientes cadastrados com CPF/CNPJ formatado automaticamente."""
    conexao = sqlite3.connect(DB_PATH)
    cursor = conexao.cursor()
    cursor.execute("SELECT id, nome, cpf_cnpj FROM Clientes ORDER BY id")
    clientes = cursor.fetchall()
    conexao.close()

    print("\n=== Clientes Cadastrados ===")
    print(f"{'ID':<5} {'Nome':<30} {'CPF/CNPJ':<18}")
    print("-" * 58)
    for c in clientes:
        cpf_formatado = formatar_cpf_cnpj(c[2])
        print(f"{c[0]:<5} {c[1]:<30} {cpf_formatado:<18}")
    print()


def cadastrar_cliente_interface():
    """Fluxo de cadastro de cliente via interface."""
    print("\n=== Cadastro de Cliente ===")
    nome = input("Nome do cliente: ").strip()
    cpf_cnpj = input("CPF/CNPJ (apenas números): ").strip()

    if not nome or not cpf_cnpj:
        print("Erro: nome e CPF/CNPJ são obrigatórios.")
        return

    sucesso = cadastrar_cliente(nome, cpf_cnpj)
    if sucesso:
        print("Cliente cadastrado com sucesso!")
    else:
        print("Erro: CPF/CNPJ já cadastrado.")


def realizar_venda_interface():
    """Fluxo de realização de venda com um ou mais itens."""
    print("\n=== Realizar Venda ===")

    try:
        cliente_id = int(input("ID do cliente: ").strip())
    except ValueError:
        print("Erro: ID do cliente deve ser um número inteiro.")
        return

    cliente = buscar_cliente(cliente_id)
    if cliente is None:
        print("Erro: Cliente não encontrado!")
        return

    itens = []
    while True:
        listar_produtos()
        try:
            entrada = input("\nID do produto (0 para finalizar e seguir para nota fiscal): ").strip()
            produto_id = int(entrada)
        except ValueError:
            print("Erro: ID do produto deve ser um número inteiro.")
            continue

        if produto_id == 0:
            if not itens:
                print("Erro: a venda deve ter pelo menos um item.")
                continue
            break

        produto = buscar_produto(produto_id)
        if produto is None:
            print("Erro: Produto não encontrado!")
            continue

        try:
            quantidade = int(input(f"Quantidade (estoque disponível: {produto[3]}): ").strip())
        except ValueError:
            print("Erro: quantidade deve ser um número inteiro.")
            continue

        if quantidade <= 0:
            print("Erro: quantidade deve ser maior que zero.")
            continue

        itens.append((produto_id, quantidade))
        print(f"✓ Item adicionado: {produto[1]} x{quantidade}")

    ok, mensagem = realizar_venda(cliente_id, itens)
    if not ok:
        print(f"\nErro: {mensagem}")
        return

    print(f"\n{mensagem}")

    conexao = sqlite3.connect(DB_PATH)
    cursor = conexao.cursor()
    cursor.execute("SELECT id, valor_total FROM Vendas WHERE cliente_id = ? ORDER BY id DESC LIMIT 1", (cliente_id,))
    ultima_venda = cursor.fetchone()
    conexao.close()

    if ultima_venda:
        venda_id, valor_total = ultima_venda
        print(f"Venda ID: {venda_id} | Valor total: R$ {valor_total:.2f}")

        emitir = input("\nDeseja emitir nota fiscal agora? (s/n): ").strip().lower()
        if emitir == "s":
            emitir_nota_fiscal_interface(venda_id)


# ============================================================================
# Sistema de Nota Fiscal
# ============================================================================

def emitir_nota_fiscal_interface(venda_id):
    """Emite a nota fiscal de uma venda específica."""
    print("\n=== Emissão de Nota Fiscal ===")

    dados = obter_dados_nota_fiscal(venda_id)
    if dados is None:
        print("Erro: Venda não encontrada!")
        return

    if dados["numero_nota"] is not None:
        print(f"Esta venda já possui nota fiscal emitida (Nº {dados['numero_nota']}).")
        return

    ok, numero_nota = emitir_nota_fiscal(venda_id)
    if not ok:
        print(f"\nErro: {numero_nota}")
        return

    print(f"\n✓ Nota fiscal emitida com sucesso!")
    print(f"  Número: {numero_nota}")
    print(f"  Série: 001")

    # Obter dados atualizados após a emissão
    dados = obter_dados_nota_fiscal(venda_id)
    imprimir_nota_fiscal(dados)


def imprimir_nota_fiscal(dados):
    """Imprime a nota fiscal formatada como documento fiscal."""
    print("\n" + "=" * 60)
    print("                    NOTA FISCAL")
    print("=" * 60)
    print(f"Número: {dados['numero_nota']:<10} Série: {dados['serie']}")
    print(f"Chave de acesso: {dados['chave_acesso']}")
    print(f"Data de emissão: {dados['data_emissao']}")
    print("-" * 60)
    print(f"ESTABELECIMENTO: Mini-ERP Comercial")
    print(f"CNPJ Estabelecimento: 00.000.000/0001-00")
    print("-" * 60)
    print(f"CLIENTE: {dados['cliente_nome']}")
    print(f"CPF/CNPJ: {formatar_cpf_cnpj(dados['cliente_cpf_cnpj'])}")
    print("-" * 60)
    print(f"{'Item':<6} {'Produto':<30} {'Qtd':<6} {'Unitário':<10} {'Subtotal':<10}")
    print("-" * 60)
    for item in dados["itens"]:
        print(
            f"{item['item_id']:<6} "
            f"{item['descricao']:<30} "
            f"{item['quantidade']:<6} "
            f"R$ {item['preco_unitario']:<9.2f} "
            f"R$ {item['subtotal']:<9.2f}"
        )
    print("-" * 60)
    print(f"{'VALOR TOTAL:':<48} R$ {dados['valor_total']:.2f}")
    print("=" * 60)
    print("Obrigado pela preferência!")
    print("=" * 60)


def listar_vendas_cliente(cliente_id):
    """Exibe as vendas de um cliente com status da nota fiscal."""
    vendas = buscar_vendas_cliente(cliente_id)
    if not vendas:
        print("\nNenhuma venda encontrada para este cliente.")
        return

    print("\n=== Vendas do Cliente ===")
    print(f"{'Venda ID':<10} {'Data':<20} {'Valor':<12} {'Nota Fiscal':<15} {'Status':<10}")
    print("-" * 72)

    for venda in vendas:
        venda_id, data_venda, valor_total, numero_nota, serie = venda
        if numero_nota is not None:
            nf_info = f"{numero_nota}/{serie}"
            status = "Emitida"
        else:
            nf_info = "Não emitida"
            status = "Pendente"
        print(
            f"{venda_id:<10} {data_venda:<20} R$ {valor_total:<11.2f} "
            f"{nf_info:<15} {status:<10}"
        )
    print()


def menu_principal():
    """Loop principal da interface."""
    while True:
        print("\n" + "=" * 45)
        print("   Mini-ERP - Interface do Operador")
        print("=" * 45)
        print("1. Listar produtos")
        print("2. Listar clientes (com CPF/CNPJ formatado)")
        print("3. Cadastrar cliente")
        print("4. Realizar venda (múltiplos itens)")
        print("5. Emitir nota fiscal de uma venda")
        print("6. Ver vendas e notas fiscais de um cliente")
        print("7. Sair")
        print("-" * 45)

        opcao = input("Escolha uma opção: ").strip()

        if opcao == "1":
            listar_produtos()
        elif opcao == "2":
            listar_clientes()
        elif opcao == "3":
            cadastrar_cliente_interface()
        elif opcao == "4":
            realizar_venda_interface()
        elif opcao == "5":
            try:
                vid = int(input("ID da venda para emitir nota fiscal: ").strip())
                dados = obter_dados_nota_fiscal(vid)
                if dados is None:
                    print("Erro: Venda não encontrada!")
                elif dados["numero_nota"] is not None:
                    print(f"Esta venda já possui nota fiscal (Nº {dados['numero_nota']}).")
                    imprimir_nota_fiscal(dados)
                else:
                    emitir_nota_fiscal_interface(vid)
            except ValueError:
                print("Erro: ID da venda inválido.")
        elif opcao == "6":
            try:
                cid = int(input("ID do cliente: ").strip())
                listar_vendas_cliente(cid)
            except ValueError:
                print("Erro: ID do cliente inválido.")
        elif opcao == "7":
            print("Encerrando o sistema...")
            break
        else:
            print("Opção inválida. Tente novamente.")


if __name__ == "__main__":
    menu_principal()