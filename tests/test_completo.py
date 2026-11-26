"""
Testes abrangentes para identificar todos os erros do Mini-ERP.
"""

import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from vendas import (
    realizar_venda,
    validar_venda,
    buscar_produto,
    buscar_cliente,
    cadastrar_cliente,
    buscar_vendas_cliente,
    obter_dados_nota_fiscal,
    emitir_nota_fiscal,
    DB_PATH,
)
from interface import formatar_cpf_cnpj

import sqlite3


def recriar_banco_teste():
    """Recria o banco de teste limpo."""
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    with open(os.path.join(os.path.dirname(DB_PATH), "criar_banco.sql"), 'r', encoding='utf-8') as f:
        schema = f.read()
    conn.executescript(schema)
    conn.close()


class TestFormatoCPFCNPJ(unittest.TestCase):
    """Testes de formatação automática de CPF/CNPJ."""

    def test_cpf_11_digitos(self):
        resultado = formatar_cpf_cnpj("12345678900")
        self.assertEqual(resultado, "123.456.789-00")

    def test_cnpj_14_digitos(self):
        resultado = formatar_cpf_cnpj("12345678000190")
        self.assertEqual(resultado, "12.345.678/0001-90")

    def test_valor_invalido(self):
        resultado = formatar_cpf_cnpj("12345")
        self.assertEqual(resultado, "12345")

    def test_string_vazia(self):
        resultado = formatar_cpf_cnpj("")
        self.assertEqual(resultado, "")


class TestVendaBasica(unittest.TestCase):
    """Testes de vendas básicas."""

    def setUp(self):
        recriar_banco_teste()

    def test_venda_sucesso_um_item(self):
        ok, msg = realizar_venda(1, [(1, 1)])
        self.assertTrue(ok)
        self.assertEqual(msg, "Venda realizada com sucesso")

    def test_venda_sucesso_varios_itens(self):
        ok, msg = realizar_venda(1, [(1, 2), (2, 1), (5, 3)])
        self.assertTrue(ok)
        self.assertEqual(msg, "Venda realizada com sucesso")

    def test_estoque_insuficiente(self):
        ok, msg = realizar_venda(1, [(3, 100)])
        self.assertFalse(ok)
        self.assertIn("Estoque insuficiente", msg)

    def test_cliente_inexistente(self):
        ok, msg = realizar_venda(9999, [(1, 1)])
        self.assertFalse(ok)
        self.assertEqual(msg, "Cliente não encontrado!")

    def test_produto_inexistente(self):
        ok, msg = realizar_venda(1, [(9999, 1)])
        self.assertFalse(ok)
        self.assertIn("Produto não encontrado", msg)

    def test_quantidade_zero(self):
        ok, msg = realizar_venda(1, [(1, 0)])
        self.assertFalse(ok)
        self.assertIn("Quantidade inválida", msg)

    def test_quantidade_negativa(self):
        ok, msg = realizar_venda(1, [(1, -1)])
        self.assertFalse(ok)
        self.assertIn("Quantidade inválida", msg)

    def test_lista_vazia(self):
        ok, msg = realizar_venda(1, [])
        self.assertFalse(ok)
        self.assertEqual(msg, "A venda deve conter pelo menos um item.")

    def test_estoque_nao_altera_em_falha(self):
        produto_antes = buscar_produto(3)
        estoque_antes = produto_antes[3]
        realizar_venda(1, [(3, 1000)])
        produto_depois = buscar_produto(3)
        estoque_depois = produto_depois[3]
        self.assertEqual(estoque_antes, estoque_depois)

    def test_baixa_estoque_apos_venda(self):
        produto_antes = buscar_produto(1)
        estoque_antes = produto_antes[3]
        realizar_venda(1, [(1, 2)])
        produto_depois = buscar_produto(1)
        estoque_depois = produto_depois[3]
        self.assertEqual(estoque_depois, estoque_antes - 2)


class TestCadastroCliente(unittest.TestCase):
    """Testes de cadastro de cliente."""

    def setUp(self):
        recriar_banco_teste()

    def test_cadastro_sucesso(self):
        resultado = cadastrar_cliente("Novo Cliente", "11.111.111/0001-11")
        self.assertTrue(resultado)

    def test_cadastro_duplicado(self):
        cadastrar_cliente("Cliente 1", "22.222.222/0001-22")
        resultado = cadastrar_cliente("Cliente 2", "22.222.222/0001-22")
        self.assertFalse(resultado)

    def test_buscar_cliente_existente(self):
        cliente = buscar_cliente(1)
        self.assertIsNotNone(cliente)
        self.assertEqual(cliente[1], "Maria Silva")

    def test_buscar_cliente_inexistente(self):
        cliente = buscar_cliente(9999)
        self.assertIsNone(cliente)


class TestNotaFiscal(unittest.TestCase):
    """Testes de emissão de nota fiscal."""

    def setUp(self):
        recriar_banco_teste()

    def test_emitir_nota_fiscal_sucesso(self):
        ok, msg = realizar_venda(1, [(1, 1)])
        self.assertTrue(ok)
        vendas = buscar_vendas_cliente(1)
        venda_id = vendas[0][0]
        ok, numero_nota = emitir_nota_fiscal(venda_id)
        self.assertTrue(ok)
        self.assertIsInstance(numero_nota, int)
        self.assertGreater(numero_nota, 0)

    def test_nota_fiscal_duplicada(self):
        ok, msg = realizar_venda(1, [(1, 1)])
        self.assertTrue(ok)
        vendas = buscar_vendas_cliente(1)
        venda_id = vendas[0][0]
        emitir_nota_fiscal(venda_id)
        ok, msg = emitir_nota_fiscal(venda_id)
        self.assertFalse(ok)
        self.assertIn("já emitida", msg)

    def test_nota_fiscal_venda_inexistente(self):
        ok, msg = emitir_nota_fiscal(9999)
        self.assertFalse(ok)
        self.assertIn("não encontrada", msg)

    def test_obter_dados_nota_fiscal(self):
        ok, msg = realizar_venda(1, [(1, 2), (3, 1)])
        self.assertTrue(ok)
        vendas = buscar_vendas_cliente(1)
        venda_id = vendas[0][0]
        emitir_nota_fiscal(venda_id)
        dados = obter_dados_nota_fiscal(venda_id)
        self.assertIsNotNone(dados)
        self.assertEqual(dados["cliente_nome"], "Maria Silva")
        self.assertEqual(len(dados["itens"]), 2)
        self.assertEqual(dados["itens"][0]["descricao"], "Monster Lata sem açucar")
        self.assertEqual(dados["itens"][0]["quantidade"], 2)
        self.assertEqual(dados["itens"][1]["descricao"], "Conti Cola 2L")
        self.assertEqual(dados["itens"][1]["quantidade"], 1)
        self.assertEqual(dados["valor_total"], 27.0)

    def test_listar_vendas_cliente_com_nota(self):
        ok, msg = realizar_venda(1, [(1, 1)])
        self.assertTrue(ok)
        vendas = buscar_vendas_cliente(1)
        self.assertEqual(len(vendas), 1)
        self.assertIsNone(vendas[0][3])
        emitir_nota_fiscal(vendas[0][0])
        vendas_atualizadas = buscar_vendas_cliente(1)
        self.assertIsNotNone(vendas_atualizadas[0][3])


class TestTransacaoIntegridade(unittest.TestCase):
    """Testes de integridade de transação (commit/rollback)."""

    def setUp(self):
        recriar_banco_teste()

    def test_venda_atomica(self):
        ok, msg = realizar_venda(1, [(1, 1), (3, 5)])
        self.assertFalse(ok)
        self.assertIn("Estoque insuficiente", msg)
        produto1 = buscar_produto(1)
        self.assertEqual(produto1[3], 18)

    def test_venda_com_item_valido_reduz_estoque(self):
        estoque_antes_prod1 = buscar_produto(1)[3]
        estoque_antes_prod2 = buscar_produto(2)[3]
        realizar_venda(1, [(1, 2), (2, 3)])
        self.assertEqual(buscar_produto(1)[3], estoque_antes_prod1 - 2)
        self.assertEqual(buscar_produto(2)[3], estoque_antes_prod2 - 3)


class TestConsultasBanco(unittest.TestCase):
    """Testes de consultas diretas ao banco."""

    def setUp(self):
        recriar_banco_teste()

    def test_tabela_notafiscal_existe(self):
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='NotaFiscal'")
        resultado = cursor.fetchone()
        conn.close()
        self.assertIsNotNone(resultado)

    def test_estoque_minimo_coluna_existe(self):
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(Produtos)")
        colunas = [col[1] for col in cursor.fetchall()]
        conn.close()
        self.assertIn("estoque_minimo", colunas)

    def test_consulta_estoque_critico(self):
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT descricao, quantidade_estoque, estoque_minimo "
            "FROM Produtos WHERE quantidade_estoque <= estoque_minimo"
        )
        resultados = cursor.fetchall()
        conn.close()
        descricoes = [r[0] for r in resultados]
        self.assertIn("Conti Cola 2L", descricoes)


if __name__ == "__main__":
    unittest.main()