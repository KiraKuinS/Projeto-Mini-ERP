"""
Interface simples de linha de comando para o operador do Mini-ERP.

Permite cadastrar clientes, realizar vendas (com um ou mais itens), emitir
notas fiscais e consultar vendas por cliente.
Toda a lógica de negócio permanece em src/vendas.py; este arquivo apenas
coleta entradas do usuário e exibe saídas formatadas.
"""

import sqlite3
import os
from vendas import (
    realizar_venda,
    cadastrar_cliente,
    buscar_produto,
    buscar_cliente,
    buscar_vendas_cliente,
    emitir_nota_fiscal,
    obter_dados_nota_fiscal,
    validar_cpf_cnpj,
    autenticar_admin,
    listar_produtos_admin,
    adicionar_produto,
    atualizar_estoque,
    alterar_preco,
    remover_produto,
    produtos_estoque_baixo,
)

DB_PATH = "sql/mini_erp.db"

# Utilitários de interface

def limpar_tela():
    """Limpa a tela do terminal."""
    os.system('cls' if os.name == 'nt' else 'clear')


def pausar():
    """Pausa a execução esperando o usuário pressionar Enter."""
    input("\nPressione Enter para continuar...")


def cabecalho(titulo):
    """Exibe um cabeçalho formatado na tela."""
    print("=" * 50)
    print(f"   {titulo}")
    print("=" * 50)


def linha():
    """Imprime uma linha separadora."""
    print("-" * 50)


# ============================================================================
# Utilitários de formatação
# ============================================================================

def formatar_cpf_cnpj(valor):
    """
    Formata automaticamente CPF ou CNPJ para exibição.

    CPF:  000.000.000-00
    CNPJ: 00.000.000/0000-00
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
    limpar_tela()
    cabecalho("Produtos Disponíveis")

    conexao = sqlite3.connect(DB_PATH)
    cursor = conexao.cursor()
    cursor.execute("SELECT id, descricao, preco, quantidade_estoque FROM Produtos ORDER BY id")
    produtos = cursor.fetchall()
    conexao.close()

    if not produtos:
        print("\nNenhum produto cadastrado.")
    else:
        print(f"\n{'ID':<5} {'Descrição':<30} {'Preço':<10} {'Estoque':<8}")
        linha()
        for p in produtos:
            print(f"{p[0]:<5} {p[1]:<30} R$ {p[2]:<9.2f} {p[3]:<8}")
        print()

    pausar()


def listar_clientes():
    """Exibe todos os clientes cadastrados com CPF/CNPJ formatado automaticamente."""
    limpar_tela()
    cabecalho("Clientes Cadastrados")

    conexao = sqlite3.connect(DB_PATH)
    cursor = conexao.cursor()
    cursor.execute("SELECT id, nome, cpf_cnpj FROM Clientes ORDER BY id")
    clientes = cursor.fetchall()
    conexao.close()

    if not clientes:
        print("\nNenhum cliente cadastrado.")
    else:
        print(f"\n{'ID':<5} {'Nome':<30} {'CPF/CNPJ':<18}")
        linha()
        for c in clientes:
            cpf_formatado = formatar_cpf_cnpj(c[2])
            print(f"{c[0]:<5} {c[1]:<30} {cpf_formatado:<18}")
        print()

    pausar()


def cadastrar_cliente_interface():
    """Fluxo de cadastro de cliente via interface."""
    limpar_tela()
    cabecalho("Cadastro de Cliente")

    nome = input("\nNome do cliente: ").strip()
    cpf_cnpj = input("CPF/CNPJ (apenas números): ").strip()

    if not nome or not cpf_cnpj:
        print("\nErro: nome e CPF/CNPJ são obrigatórios.")
        pausar()
        return

    # Valida CPF/CNPJ antes de cadastrar
    valido, mensagem = validar_cpf_cnpj(cpf_cnpj)
    if not valido:
        print(f"\nErro: {mensagem}")
        pausar()
        return

    sucesso = cadastrar_cliente(nome, cpf_cnpj)
    if sucesso:
        print("\nCliente cadastrado com sucesso!")
    else:
        print("\nErro: CPF/CNPJ já cadastrado.")

    pausar()

def realizar_venda_interface():
    """Fluxo de realização de venda com um ou mais itens."""
    limpar_tela()
    cabecalho("Realizar Venda")

    try:
        cliente_id = int(input("\nID do cliente: ").strip())
    except ValueError:
        print("\nErro: ID do cliente deve ser um número inteiro.")
        pausar()
        return

    cliente = buscar_cliente(cliente_id)
    if cliente is None:
        print("\nErro: Cliente não encontrado!")
        pausar()
        return

    print(f"\nCliente: {cliente[1]}")
    linha()

    itens = []
    while True:
        print(f"\nItens adicionados: {len(itens)}")
        for idx, (pid, qtd) in enumerate(itens, 1):
            prod = buscar_produto(pid)
            print(f"  {idx}. {prod[1]} x{qtd} - R$ {prod[2] * qtd:.2f}")

        print("\nProdutos disponíveis:")
        conexao = sqlite3.connect(DB_PATH)
        cursor = conexao.cursor()
        cursor.execute("SELECT id, descricao, preco, quantidade_estoque FROM Produtos ORDER BY id")
        produtos = cursor.fetchall()
        conexao.close()

        if not produtos:
            print("  Nenhum produto cadastrado.")
            break

        print(f"\n{'ID':<5} {'Descrição':<30} {'Preço':<10} {'Estoque':<8}")
        linha()
        for p in produtos:
            print(f"{p[0]:<5} {p[1]:<30} R$ {p[2]:<9.2f} {p[3]:<8}")

        try:
            entrada = input("\nID do produto (0 para finalizar): ").strip()
            produto_id = int(entrada)
        except ValueError:
            print("\nErro: ID do produto deve ser um número inteiro.")
            continue

        if produto_id == 0:
            if not itens:
                print("\nErro: a venda deve ter pelo menos um item.")
                continue
            break

        produto = buscar_produto(produto_id)
        if produto is None:
            print("\nErro: Produto não encontrado!")
            continue

        try:
            quantidade = int(input(f"Quantidade (estoque disponível: {produto[3]}): ").strip())
        except ValueError:
            print("\nErro: quantidade deve ser um número inteiro.")
            continue

        if quantidade <= 0:
            print("\nErro: quantidade deve ser maior que zero.")
            continue

        if quantidade > produto[3]:
            print(f"\nErro: estoque insuficiente. Disponível: {produto[3]}")
            continue

        itens.append((produto_id, quantidade))
        print(f"\n✓ Item adicionado: {produto[1]} x{quantidade}")

    ok, mensagem = realizar_venda(cliente_id, itens)
    print(f"\n{mensagem}")

    if ok:
        conexao = sqlite3.connect(DB_PATH)
        cursor = conexao.cursor()
        cursor.execute("SELECT id, valor_total FROM Vendas WHERE cliente_id = ? ORDER BY id DESC LIMIT 1", (cliente_id,))
        ultima_venda = cursor.fetchone()
        conexao.close()

        if ultima_venda:
            venda_id, valor_total = ultima_venda
            print(f"\nVenda ID: {venda_id} | Valor total: R$ {valor_total:.2f}")

            emitir = input("\nDeseja emitir nota fiscal agora? (s/n): ").strip().lower()
            if emitir == "s":
                limpar_tela()
                emitir_nota_fiscal_interface(venda_id)
                pausar()
                return

    pausar()


# ============================================================================
# Sistema de Nota Fiscal
# ============================================================================

def emitir_nota_fiscal_interface(venda_id):
    """Emite a nota fiscal de uma venda específica."""
    limpar_tela()
    cabecalho("Emissão de Nota Fiscal")

    dados = obter_dados_nota_fiscal(venda_id)
    if dados is None:
        print("\nErro: Venda não encontrada!")
        pausar()
        return

    if dados["numero_nota"] is not None:
        print(f"\nEsta venda já possui nota fiscal emitida (Nº {dados['numero_nota']}).")
        imprimir_nota_fiscal(dados)
        pausar()
        return

    ok, numero_nota = emitir_nota_fiscal(venda_id)
    if not ok:
        print(f"\nErro: {numero_nota}")
        pausar()
        return

    print(f"\n✓ Nota fiscal emitida com sucesso!")
    print(f"  Número: {numero_nota}")
    print(f"  Série: 001")

    # Obter dados atualizados após a emissão
    dados = obter_dados_nota_fiscal(venda_id)
    imprimir_nota_fiscal(dados)
    pausar()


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
    limpar_tela()
    cabecalho("Vendas do Cliente")

    vendas = buscar_vendas_cliente(cliente_id)
    if not vendas:
        print("\nNenhuma venda encontrada para este cliente.")
    else:
        print(f"\n{'Venda ID':<10} {'Data':<20} {'Valor':<12} {'Nota Fiscal':<15} {'Status':<10}")
        linha()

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

    pausar()


# ============================================================================
# Menu de Administração (Gerenciamento de Produtos)
# ============================================================================

def login_admin():
    """Solicita senha de administrador e retorna True se autenticado."""
    limpar_tela()
    cabecalho("Acesso ao Administrador")
    print("\nAcesso restrito ao administrador do sistema.")
    senha = input("\nDigite a senha de administrador: ").strip()

    if autenticar_admin(senha):
        print("\n✓ Acesso liberado!")
        pausar()
        return True
    else:
        print("\n✗ Senha incorreta. Acesso negado.")
        pausar()
        return False


def menu_admin():
    """Menu de gerenciamento de produtos (apenas para administrador)."""
    while True:
        limpar_tela()
        cabecalho("Admin - Gerenciamento de Produtos")
        print("\n1. Listar todos os produtos")
        print("2. Adicionar novo produto")
        print("3. Atualizar estoque de um produto")
        print("4. Alterar preço de um produto")
        print("5. Remover um produto")
        print("6. Produtos com estoque baixo (alerta)")
        print("7. Voltar ao menu principal")
        print("-" * 50)

        opcao = input("Escolha uma opção: ").strip()

        if opcao == "1":
            listar_produtos_admin_interface()
        elif opcao == "2":
            adicionar_produto_interface()
        elif opcao == "3":
            atualizar_estoque_interface()
        elif opcao == "4":
            alterar_preco_interface()
        elif opcao == "5":
            remover_produto_interface()
        elif opcao == "6":
            estoque_baixo_interface()
        elif opcao == "7":
            break
        else:
            print("\nOpção inválida. Tente novamente.")
            pausar()


def listar_produtos_admin_interface():
    """Lista todos os produtos para administração."""
    limpar_tela()
    cabecalho("Todos os Produtos")

    produtos = listar_produtos_admin()
    if not produtos:
        print("\nNenhum produto cadastrado.")
    else:
        print(f"\n{'ID':<5} {'Descrição':<30} {'Preço':<10} {'Estoque':<8} {'Estoque Mín.':<12}")
        linha()
        for p in produtos:
            estoque_atual = p[3]
            estoque_min = p[4]
            status = "⚠ BAIXO" if estoque_atual <= estoque_min else "OK"
            print(f"{p[0]:<5} {p[1]:<30} R$ {p[2]:<9.2f} {p[3]:<8} {estoque_min:<12} [{status}]")
        print()

    pausar()


def adicionar_produto_interface():
    """Interface para adicionar novo produto."""
    limpar_tela()
    cabecalho("Adicionar Produto")

    descricao = input("\nDescrição do produto: ").strip()
    if not descricao:
        print("\nErro: descrição é obrigatória.")
        pausar()
        return

    try:
        preco = float(input("Preço unitário (R$): ").strip())
    except ValueError:
        print("\nErro: preço inválido.")
        pausar()
        return

    try:
        estoque = int(input("Quantidade inicial em estoque: ").strip())
    except ValueError:
        print("\nErro: quantidade inválida.")
        pausar()
        return

    try:
        estoque_min = int(input("Estoque mínimo para alerta (padrão 5): ").strip() or "5")
    except ValueError:
        print("\nErro: estoque mínimo inválido.")
        pausar()
        return

    ok, resultado = adicionar_produto(descricao, preco, estoque, estoque_min)
    if ok:
        print(f"\n✓ Produto adicionado com sucesso! ID: {resultado}")
    else:
        print(f"\n✗ Erro: {resultado}")

    pausar()


def atualizar_estoque_interface():
    """Interface para atualizar estoque de produto."""
    limpar_tela()
    cabecalho("Atualizar Estoque")

    try:
        produto_id = int(input("\nID do produto: ").strip())
    except ValueError:
        print("\nErro: ID inválido.")
        pausar()
        return

    produto = buscar_produto(produto_id)
    if produto is None:
        print("\nErro: Produto não encontrado.")
        pausar()
        return

    print(f"\nProduto: {produto[1]}")
    print(f"Estoque atual: {produto[3]}")

    try:
        nova_qtd = int(input("Nova quantidade: ").strip())
    except ValueError:
        print("\nErro: quantidade inválida.")
        pausar()
        return

    ok, mensagem = atualizar_estoque(produto_id, nova_qtd)
    if ok:
        print(f"\n✓ {mensagem}")
    else:
        print(f"\n✗ Erro: {mensagem}")

    pausar()


def alterar_preco_interface():
    """Interface para alterar preço de produto."""
    limpar_tela()
    cabecalho("Alterar Preço")

    try:
        produto_id = int(input("\nID do produto: ").strip())
    except ValueError:
        print("\nErro: ID inválido.")
        pausar()
        return

    produto = buscar_produto(produto_id)
    if produto is None:
        print("\nErro: Produto não encontrado.")
        pausar()
        return

    print(f"\nProduto: {produto[1]}")
    print(f"Preço atual: R$ {produto[2]:.2f}")

    try:
        novo_preco = float(input("Novo preço (R$): ").strip())
    except ValueError:
        print("\nErro: preço inválido.")
        pausar()
        return

    ok, mensagem = alterar_preco(produto_id, novo_preco)
    if ok:
        print(f"\n✓ {mensagem}")
    else:
        print(f"\n✗ Erro: {mensagem}")

    pausar()


def remover_produto_interface():
    """Interface para remover produto."""
    limpar_tela()
    cabecalho("Remover Produto")

    try:
        produto_id = int(input("\nID do produto: ").strip())
    except ValueError:
        print("\nErro: ID inválido.")
        pausar()
        return

    produto = buscar_produto(produto_id)
    if produto is None:
        print("\nErro: Produto não encontrado.")
        pausar()
        return

    print(f"\nProduto: {produto[1]}")
    print(f"Preço: R$ {produto[2]:.2f}")
    print(f"Estoque: {produto[3]}")

    confirmar = input("\nConfirma a remoção? (s/n): ").strip().lower()
    if confirmar != "s":
        print("\nRemoção cancelada.")
        pausar()
        return

    ok, mensagem = remover_produto(produto_id)
    if ok:
        print(f"\n✓ {mensagem}")
    else:
        print(f"\n✗ Erro: {mensagem}")

    pausar()


def estoque_baixo_interface():
    """Lista produtos com estoque baixo."""
    limpar_tela()
    cabecalho("Alerta - Estoque Baixo")

    produtos = produtos_estoque_baixo()
    if not produtos:
        print("\n✓ Todos os produtos estão com estoque adequado.")
    else:
        print(f"\n{'ID':<5} {'Descrição':<30} {'Estoque Atual':<15} {'Estoque Mín.':<12}")
        linha()
        for p in produtos:
            print(f"{p[0]:<5} {p[1]:<30} {p[2]:<15} {p[3]:<12}")
        print()
        print("⚠ Recomenda-se reabastecer estes produtos.")

    pausar()


def menu_principal():
    """Loop principal da interface."""
    while True:
        limpar_tela()
        cabecalho("Mini-ERP - Interface do Operador")
        print("\n1. Listar produtos")
        print("2. Listar clientes (com CPF/CNPJ formatado)")
        print("3. Cadastrar cliente")
        print("4. Realizar venda (múltiplos itens)")
        print("5. Emitir nota fiscal de uma venda")
        print("6. Ver vendas e notas fiscais de um cliente")
        print("7. Acesso ao Administrador (gerenciar produtos)")
        print("8. Sair")
        print("-" * 50)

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
                vid = int(input("\nID da venda para emitir nota fiscal: ").strip())
                dados = obter_dados_nota_fiscal(vid)
                if dados is None:
                    print("\nErro: Venda não encontrada!")
                    pausar()
                elif dados["numero_nota"] is not None:
                    limpar_tela()
                    imprimir_nota_fiscal(dados)
                    pausar()
                else:
                    emitir_nota_fiscal_interface(vid)
            except ValueError:
                print("\nErro: ID da venda inválido.")
                pausar()
        elif opcao == "6":
            try:
                cid = int(input("\nID do cliente: ").strip())
                listar_vendas_cliente(cid)
            except ValueError:
                print("\nErro: ID do cliente inválido.")
                pausar()
        elif opcao == "7":
            if login_admin():
                menu_admin()
        elif opcao == "8":
            limpar_tela()
            print("\nEncerrando o sistema...\n")
            break
        else:
            print("\nOpção inválida. Tente novamente.")
            pausar()


if __name__ == "__main__":
    menu_principal()