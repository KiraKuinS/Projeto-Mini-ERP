import sqlite3
import random

DB_PATH = "sql/mini_erp.db"

ADMIN_SENHA = "admin123"


def _conectar():
    """Cria uma conexão com o banco SQLite com PRAGMA foreign_keys = ON."""
    conexao = sqlite3.connect(DB_PATH)
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao


def validar_cpf_cnpj(cpf_cnpj):
    """
    Validação básica de CPF ou CNPJ.

    Verifica apenas a quantidade de dígitos numéricos:
    - CPF: exatamente 11 dígitos
    - CNPJ: exatamente 14 dígitos

    Não valida dígitos verificadores (será implementado futuramente).

    Args:
        cpf_cnpj: string com o CPF/CNPJ

    Returns:
        (True, tipo) se válido, ou (False, mensagem_erro) se inválido.
        tipo é 'cpf' ou 'cnpj'.
    """
    numeros = "".join(filter(str.isdigit, str(cpf_cnpj)))

    if len(numeros) == 11:
        return True, "cpf"
    elif len(numeros) == 14:
        return True, "cnpj"
    else:
        return False, "CPF/CNPJ inválido. Deve conter 11 dígitos (CPF) ou 14 dígitos (CNPJ)."


def buscar_produto(produto_id):
    """Busca um produto pelo ID. Retorna tupla ou None."""
    conexao = _conectar()
    cursor = conexao.cursor()
    cursor.execute("SELECT * FROM Produtos WHERE id = ?", (produto_id,))
    produto = cursor.fetchone()
    conexao.close()
    return produto


def buscar_cliente(cliente_id):
    """Busca um cliente pelo ID. Retorna tupla ou None."""
    conexao = _conectar()
    cursor = conexao.cursor()
    cursor.execute("SELECT * FROM Clientes WHERE id = ?", (cliente_id,))
    cliente = cursor.fetchone()
    conexao.close()
    return cliente


def cadastrar_cliente(nome, cpf_cnpj):
    """Cadastra um novo cliente. Retorna True se sucesso, False se CPF/CNPJ duplicado ou inválido."""
    # Validação básica de CPF/CNPJ
    valido, mensagem = validar_cpf_cnpj(cpf_cnpj)
    if not valido:
        return False

    conexao = _conectar()
    cursor = conexao.cursor()
    try:
        cursor.execute(
            "INSERT INTO Clientes (nome, cpf_cnpj) VALUES (?, ?)",
            (nome, cpf_cnpj),
        )
        conexao.commit()
        return True
    except sqlite3.IntegrityError:
        conexao.rollback()
        return False
    finally:
        conexao.close()


def validar_venda(cliente_id, itens):
    """
    Valida uma venda completa antes de qualquer gravação no banco.

    Args:
        cliente_id: ID do cliente (int)
        itens: lista de tuplas (produto_id, quantidade)

    Returns:
        (True, "OK") se válido, ou (False, mensagem_erro) em caso de falha.
    """
    # Regra 1: validar o cliente
    cliente = buscar_cliente(cliente_id)
    if cliente is None:
        return False, "Cliente não encontrado!"

    # Regra 2: a venda deve ter pelo menos um item
    if not itens or len(itens) == 0:
        return False, "A venda deve conter pelo menos um item."

    # Regra 3: validar cada item individualmente
    for produto_id, quantidade in itens:
        produto = buscar_produto(produto_id)

        if produto is None:
            return False, f"Produto não encontrado! (ID: {produto_id})"

        if quantidade <= 0:
            return False, f"Quantidade inválida para o produto ID {produto_id}."

        # produto[3] = quantidade_estoque
        if produto[3] < quantidade:
            return False, f"Estoque insuficiente para o produto '{produto[1]}'."

    return True, "OK"


def calcular_total(itens_com_preco):
    """
    Calcula o valor total da venda somando preço × quantidade de cada item.

    Args:
        itens_com_preco: lista de tuplas (preco_unitario, quantidade)

    Returns:
        Valor total (float).
    """
    return sum(preco * quantidade for preco, quantidade in itens_com_preco)


def criar_venda(cliente_id, itens):
    """
    Registra uma venda com um ou mais itens em uma única transação.

    Todas as operações (inserir venda, inserir itens, dar baixa no estoque)
    ocorrem dentro de um BEGIN TRANSACTION / COMMIT. Se qualquer passo falhar,
    um ROLLBACK desfaz tudo e nenhum dado é alterado.

    Args:
        cliente_id: ID do cliente (int)
        itens: lista de tuplas (produto_id, quantidade)

    Returns:
        (True, "Venda realizada com sucesso") ou (False, mensagem_erro).
    """
    # Buscar preços dos produtos para calcular o total antes de gravar
    itens_com_preco = []
    for produto_id, quantidade in itens:
        produto = buscar_produto(produto_id)
        preco = produto[2]  # produto[2] = preco
        itens_com_preco.append((preco, quantidade))

    total = calcular_total(itens_com_preco)

    conexao = _conectar()
    cursor = conexao.cursor()

    try:
        # 1. Insere o cabeçalho da venda
        cursor.execute(
            "INSERT INTO Vendas (cliente_id, valor_total) VALUES (?, ?)",
            (cliente_id, total),
        )
        venda_id = cursor.lastrowid

        # 2. Insere cada item e dá baixa automática no estoque
        for (produto_id, quantidade), (preco, _) in zip(itens, itens_com_preco):
            cursor.execute(
                "INSERT INTO Itens_Venda "
                "(venda_id, produto_id, quantidade, preco_unitario) "
                "VALUES (?, ?, ?, ?)",
                (venda_id, produto_id, quantidade, preco),
            )
            cursor.execute(
                "UPDATE Produtos "
                "SET quantidade_estoque = quantidade_estoque - ? "
                "WHERE id = ?",
                (quantidade, produto_id),
            )

        conexao.commit()
        return True, "Venda realizada com sucesso"
    except sqlite3.IntegrityError:
        conexao.rollback()
        return False, "Erro ao registrar venda"
    finally:
        conexao.close()


def realizar_venda(cliente_id, itens):
    """
    Função principal para realizar uma venda.

    Fluxo:
        1. Valida cliente e todos os itens (sem gravar nada).
        2. Se válido, registra a venda com baixa de estoque em transação única.

    Args:
        cliente_id: ID do cliente (int)
        itens: lista de tuplas (produto_id, quantidade)

    Returns:
        (True, mensagem_sucesso) ou (False, mensagem_erro).
    """
    ok, mensagem = validar_venda(cliente_id, itens)
    if not ok:
        return False, mensagem

    return criar_venda(cliente_id, itens)


def buscar_vendas_cliente(cliente_id):
    """
    Busca todas as vendas de um cliente, incluindo se já possuem nota fiscal.

    Args:
        cliente_id: ID do cliente (int)

    Returns:
        Lista de tuplas: (venda_id, data_venda, valor_total, numero_nota, serie)
    """
    conexao = _conectar()
    cursor = conexao.cursor()

    cursor.execute(
        "SELECT v.id, v.data_venda, v.valor_total, nf.numero_nota, nf.serie "
        "FROM Vendas v "
        "LEFT JOIN NotaFiscal nf ON nf.venda_id = v.id "
        "WHERE v.cliente_id = ? ORDER BY v.data_venda DESC",
        (cliente_id,),
    )
    vendas = cursor.fetchall()

    conexao.close()
    return vendas


def obter_dados_nota_fiscal(venda_id):
    """
    Obtém todos os dados necessários para emitir/imprimir a nota fiscal de uma venda.

    Args:
        venda_id: ID da venda (int)

    Returns:
        Dicionário com dados da nota fiscal ou None se a venda não existir.
    """
    conexao = _conectar()
    cursor = conexao.cursor()

    # Dados da venda e cliente
    cursor.execute(
        "SELECT v.id, v.data_venda, v.valor_total, c.id, c.nome, c.cpf_cnpj "
        "FROM Vendas v "
        "JOIN Clientes c ON v.cliente_id = c.id "
        "WHERE v.id = ?",
        (venda_id,),
    )
    venda = cursor.fetchone()

    if venda is None:
        conexao.close()
        return None

    # Itens da venda com dados dos produtos
    cursor.execute(
        "SELECT iv.id, iv.produto_id, p.descricao, iv.quantidade, iv.preco_unitario, "
        "(iv.quantidade * iv.preco_unitario) AS subtotal "
        "FROM Itens_Venda iv "
        "JOIN Produtos p ON iv.produto_id = p.id "
        "WHERE iv.venda_id = ?",
        (venda_id,),
    )
    itens = cursor.fetchall()

    # Dados da nota fiscal se já emitida
    cursor.execute(
        "SELECT numero_nota, serie, chave_acesso, data_emissao, status "
        "FROM NotaFiscal WHERE venda_id = ?",
        (venda_id,),
    )
    nf = cursor.fetchone()

    conexao.close()

    return {
        "venda_id": venda[0],
        "data_venda": venda[1],
        "valor_total": venda[2],
        "cliente_id": venda[3],
        "cliente_nome": venda[4],
        "cliente_cpf_cnpj": venda[5],
        "numero_nota": nf[0] if nf else None,
        "serie": nf[1] if nf else None,
        "chave_acesso": nf[2] if nf else None,
        "data_emissao": nf[3] if nf else None,
        "status": nf[4] if nf else None,
        "itens": [
            {
                "item_id": item[0],
                "produto_id": item[1],
                "descricao": item[2],
                "quantidade": item[3],
                "preco_unitario": item[4],
                "subtotal": item[5],
            }
            for item in itens
        ],
    }


def emitir_nota_fiscal(venda_id):
    """
    Emite uma nota fiscal para uma venda já realizada.

    Gera número da nota, chave de acesso e registra na tabela NotaFiscal.

    Args:
        venda_id: ID da venda (int)

    Returns:
        (True, numero_nota) se sucesso, ou (False, mensagem_erro).
    """
    import random

    conexao = _conectar()
    cursor = conexao.cursor()

    try:
        # Verifica se já existe nota fiscal para esta venda
        cursor.execute("SELECT id FROM NotaFiscal WHERE venda_id = ?", (venda_id,))
        if cursor.fetchone() is not None:
            return False, "Nota fiscal já emitida para esta venda."

        # Verifica se a venda existe
        cursor.execute("SELECT valor_total FROM Vendas WHERE id = ?", (venda_id,))
        venda = cursor.fetchone()
        if venda is None:
            return False, "Venda não encontrada."

        valor_total = venda[0]

        # Gera número da nota (contador simples baseado no último + 1)
        cursor.execute("SELECT MAX(numero_nota) FROM NotaFiscal")
        ultimo_numero = cursor.fetchone()[0]
        numero_nota = (ultimo_numero or 0) + 1

        # Gera chave de acesso simplificada (44 dígitos numéricos)
        chave_acesso = "".join(str(random.randint(0, 9)) for _ in range(44))

        cursor.execute(
            "INSERT INTO NotaFiscal "
            "(venda_id, numero_nota, serie, chave_acesso, valor_total, status) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (venda_id, numero_nota, "001", chave_acesso, valor_total, "emitida"),
        )
        conexao.commit()
        return True, numero_nota
    except sqlite3.IntegrityError:
        conexao.rollback()
        return False, "Erro ao emitir nota fiscal"
    finally:
        conexao.close()


# ============================================================================
# Funções de Administração (Gerenciamento de Produtos)
# ============================================================================

def autenticar_admin(senha):
    """
    Valida a senha de administrador.

    Args:
        senha: string com a senha

    Returns:
        True se a senha estiver correta, False caso contrário.
    """
    return senha == ADMIN_SENHA


def listar_produtos_admin():
    """
    Lista todos os produtos com detalhes completos para administração.

    Returns:
        Lista de tuplas: (id, descricao, preco, quantidade_estoque, estoque_minimo)
    """
    conexao = _conectar()
    cursor = conexao.cursor()

    cursor.execute(
        "SELECT id, descricao, preco, quantidade_estoque, estoque_minimo "
        "FROM Produtos ORDER BY id"
    )
    produtos = cursor.fetchall()

    conexao.close()
    return produtos


def adicionar_produto(descricao, preco, quantidade_estoque, estoque_minimo=5):
    """
    Adiciona um novo produto ao catálogo.

    Args:
        descricao: descrição do produto (str)
        preco: preço unitário (float)
        quantidade_estoque: quantidade inicial em estoque (int)
        estoque_minimo: estoque mínimo para alerta (int, padrão 5)

    Returns:
        (True, produto_id) se sucesso, ou (False, mensagem_erro).
    """
    if not descricao or not descricao.strip():
        return False, "Descrição do produto é obrigatória."

    if preco < 0:
        return False, "Preço não pode ser negativo."

    if quantidade_estoque < 0:
        return False, "Quantidade em estoque não pode ser negativa."

    if estoque_minimo < 0:
        return False, "Estoque mínimo não pode ser negativo."

    conexao = _conectar()
    cursor = conexao.cursor()

    try:
        cursor.execute(
            "INSERT INTO Produtos (descricao, preco, quantidade_estoque, estoque_minimo) "
            "VALUES (?, ?, ?, ?)",
            (descricao.strip(), preco, quantidade_estoque, estoque_minimo),
        )
        produto_id = cursor.lastrowid
        conexao.commit()
        return True, produto_id
    except sqlite3.IntegrityError:
        conexao.rollback()
        return False, "Erro ao adicionar produto"
    finally:
        conexao.close()


def atualizar_estoque(produto_id, nova_quantidade):
    """
    Atualiza a quantidade em estoque de um produto.

    Args:
        produto_id: ID do produto (int)
        nova_quantidade: nova quantidade em estoque (int)

    Returns:
        (True, mensagem) se sucesso, ou (False, mensagem_erro).
    """
    if nova_quantidade < 0:
        return False, "Quantidade não pode ser negativa."

    conexao = _conectar()
    cursor = conexao.cursor()

    try:
        cursor.execute("SELECT id FROM Produtos WHERE id = ?", (produto_id,))
        if cursor.fetchone() is None:
            return False, "Produto não encontrado."

        cursor.execute(
            "UPDATE Produtos SET quantidade_estoque = ? WHERE id = ?",
            (nova_quantidade, produto_id),
        )
        conexao.commit()
        return True, "Estoque atualizado com sucesso"
    except sqlite3.IntegrityError:
        conexao.rollback()
        return False, "Erro ao atualizar estoque"
    finally:
        conexao.close()


def alterar_preco(produto_id, novo_preco):
    """
    Altera o preço unitário de um produto.

    Args:
        produto_id: ID do produto (int)
        novo_preco: novo preço (float)

    Returns:
        (True, mensagem) se sucesso, ou (False, mensagem_erro).
    """
    if novo_preco < 0:
        return False, "Preço não pode ser negativo."

    conexao = _conectar()
    cursor = conexao.cursor()

    try:
        cursor.execute("SELECT id FROM Produtos WHERE id = ?", (produto_id,))
        if cursor.fetchone() is None:
            return False, "Produto não encontrado."

        cursor.execute(
            "UPDATE Produtos SET preco = ? WHERE id = ?",
            (novo_preco, produto_id),
        )
        conexao.commit()
        return True, "Preço alterado com sucesso"
    except sqlite3.IntegrityError:
        conexao.rollback()
        return False, "Erro ao alterar preço"
    finally:
        conexao.close()


def remover_produto(produto_id):
    """
    Remove um produto do catálogo.

    Args:
        produto_id: ID do produto (int)

    Returns:
        (True, mensagem) se sucesso, ou (False, mensagem_erro).
    """
    conexao = _conectar()
    cursor = conexao.cursor()

    try:
        cursor.execute("SELECT id FROM Produtos WHERE id = ?", (produto_id,))
        if cursor.fetchone() is None:
            return False, "Produto não encontrado."

        cursor.execute("SELECT id FROM Itens_Venda WHERE produto_id = ? LIMIT 1", (produto_id,))
        if cursor.fetchone() is not None:
            return False, "Não é possível remover produto vinculado a vendas existentes."

        cursor.execute("DELETE FROM Produtos WHERE id = ?", (produto_id,))
        conexao.commit()
        return True, "Produto removido com sucesso"
    except sqlite3.IntegrityError:
        conexao.rollback()
        return False, "Erro ao remover produto"
    finally:
        conexao.close()


def produtos_estoque_baixo():
    """
    Lista produtos com estoque abaixo ou igual ao estoque mínimo.

    Returns:
        Lista de tuplas: (id, descricao, quantidade_estoque, estoque_minimo)
    """
    conexao = _conectar()
    cursor = conexao.cursor()

    cursor.execute(
        "SELECT id, descricao, quantidade_estoque, estoque_minimo "
        "FROM Produtos WHERE quantidade_estoque <= estoque_minimo "
        "ORDER BY quantidade_estoque ASC"
    )
    produtos = cursor.fetchall()

    conexao.close()
    return produtos


# Venda com vários itens (cliente 1 compra 2 do produto 3 e 1 do produto 5)
    print(realizar_venda(1, [(3, 2), (5, 1)]))   # (True, 'Venda realizada com sucesso')

    # Estoque insuficiente
    print(realizar_venda(1, [(3, 100)]))          # (False, 'Estoque insuficiente...')

    # Cliente não encontrado
    print(realizar_venda(999, [(3, 1)]))          # (False, 'Cliente não encontrado!')

    # Produto não encontrado
    print(realizar_venda(1, [(999, 1)]))          # (False, 'Produto não encontrado! (ID: 999)')