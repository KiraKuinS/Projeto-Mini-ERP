/**
 * Tradução da lógica de venda do Mini-ERP para ADVPL / TL++ (TOTVS Protheus).
 *
 * Este arquivo é uma referência de como a lógica de negócio implementada
 * em Python (src/vendas.py) poderia ser expressa na linguagem ADVPL,
 * usada no ambiente TOTVS Protheus.
 *
 * Observações:
 * - Em ADVPL, não existe diretório de arquivos SQL separado; as tabelas
 *   são definidas no dicionário de dados (SX1/SX2/SX3) do Protheus.
 * - As transações são gerenciadas com BeginTransaction() / EndTransaction()
 *   ou com o uso de TCommit() / TRollback() dependendo da versão.
 * - Funções como TMsg() são usadas para exibir mensagens ao usuário.
 */

#Include "TOTVS.ch"
#Include "TopConn.ch"   // se usar conexão via TopConn
#Include "RwMake.ch"

/*----------------------------------------------------------------------------*/
// Função principal: realiza a venda de um ou mais itens
/*----------------------------------------------------------------------------*/
Static Function RealizarVenda(cClienteId, aItens)
    Local lOk := .F.
    Local cMsg := ""
    Local nVendaId := 0
    Local nTotal := 0
    Local nI := 0
    Local aProduto := {}
    Local nProdutoId := 0
    Local nQuantidade := 0
    Local nPreco := 0
    Local nEstoque := 0
    Local cSql := ""

    // Validação do cliente
    If !ValidaCliente(cClienteId)
        TMsg("Cliente não encontrado!", "Erro")
        Return .F.
    EndIf

    // Validação de itens
    If Len(aItens) == 0
        TMsg("A venda deve conter pelo menos um item.", "Erro")
        Return .F.
    EndIf

    // Valida cada item antes de gravar qualquer coisa
    For nI := 1 To Len(aItens)
        nProdutoId := aItens[nI][1]
        nQuantidade := aItens[nI][2]

        aProduto := BuscaProduto(nProdutoId)
        If Len(aProduto) == 0
            TMsg("Produto não encontrado! (ID: " + cValToChar(nProdutoId) + ")", "Erro")
            Return .F.
        EndIf

        If nQuantidade <= 0
            TMsg("Quantidade inválida para o produto ID " + cValToChar(nProdutoId), "Erro")
            Return .F.
        EndIf

        // aProduto[4] é a quantidade_estoque
        nEstoque := aProduto[4]
        If nEstoque < nQuantidade
            TMsg("Estoque insuficiente para o produto '" + aProduto[2] + "'", "Erro")
            Return .F.
        EndIf
    Next nI

    // Calcula o total da venda
    For nI := 1 To Len(aItens)
        aProduto := BuscaProduto(aItens[nI][1])
        nPreco := aProduto[3]        // preco
        nQuantidade := aItens[nI][2]
        nTotal += nPreco * nQuantidade
    Next nI

    // Transação: grava venda, itens e baixa de estoque
    BeginTransaction()
    lOk := .T.

    // 1. Insere o cabeçalho da venda
    cSql := "INSERT INTO Vendas (cliente_id, valor_total) VALUES (" + cValToChar(cClienteId) + ", " + cValToChar(nTotal) + ")"
    If !SqlExecute(cSql)
        lOk := .F.
    Else
        nVendaId := LastRecId()  // ID da venda inserida

        // 2. Insere cada item e dá baixa no estoque
        For nI := 1 To Len(aItens)
            nProdutoId := aItens[nI][1]
            nQuantidade := aItens[nI][2]
            aProduto := BuscaProduto(nProdutoId)
            nPreco := aProduto[3]

            cSql := "INSERT INTO Itens_Venda (venda_id, produto_id, quantidade, preco_unitario) VALUES (" + _
                    cValToChar(nVendaId) + ", " + cValToChar(nProdutoId) + ", " + cValToChar(nQuantidade) + ", " + cValToChar(nPreco) + ")"
            If !SqlExecute(cSql)
                lOk := .F.
                Exit
            EndIf

            cSql := "UPDATE Produtos SET quantidade_estoque = quantidade_estoque - " + cValToChar(nQuantidade) + _
                    " WHERE id = " + cValToChar(nProdutoId)
            If !SqlExecute(cSql)
                lOk := .F.
                Exit
            EndIf
        Next nI
    EndIf

    If lOk
        EndTransaction()
        TMsg("Venda realizada com sucesso!", "Sucesso")
        Return .T.
    Else
        Rollback()
        TMsg("Erro ao registrar venda", "Erro")
        Return .F.
    EndIf
Return


/*----------------------------------------------------------------------------*/
// Busca um produto pelo ID no banco de dados
/*----------------------------------------------------------------------------*/
Static Function BuscaProduto(nProdutoId)
    Local aResultado := {}
    Local cSql := ""

    cSql := "SELECT id, descricao, preco, quantidade_estoque FROM Produtos WHERE id = " + cValToChar(nProdutoId)
    If SqlExecute(cSql)
        aResultado := SqlFetch()
    EndIf

    Return aResultado
Return


/*----------------------------------------------------------------------------*/
// Busca um cliente pelo ID no banco de dados
/*----------------------------------------------------------------------------*/
Static Function ValidaCliente(cClienteId)
    Local aResultado := {}
    Local cSql := ""

    cSql := "SELECT id FROM Clientes WHERE id = " + cValToChar(cClienteId)
    If SqlExecute(cSql)
        aResultado := SqlFetch()
    EndIf

    Return Len(aResultado) > 0
Return


/*----------------------------------------------------------------------------*/
// Cadastra um novo cliente
/*----------------------------------------------------------------------------*/
Static Function CadastrarCliente(cNome, cCpfCnpj)
    Local lOk := .T.
    Local cSql := ""

    cSql := "INSERT INTO Clientes (nome, cpf_cnpj) VALUES ('" + cNome + "', '" + cCpfCnpj + "')"
    If !SqlExecute(cSql)
        lOk := .F.
    EndIf

    Return lOk
Return