import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import vendas
from vendas import (
    buscar_cliente,
    buscar_produto,
    buscar_vendas_cliente,
    cadastrar_cliente,
    calcular_total,
    emitir_nota_fiscal,
    obter_dados_nota_fiscal,
    realizar_venda,
    validar_venda,
)
from interface import formatar_cpf_cnpj


def _criar_banco_temporario():
    """Cria um banco SQLite temporário limpo usando criar_banco.sql."""
    schema_path = os.path.join(os.path.dirname(vendas.DB_PATH), "criar_banco.sql")
    arquivo_temp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    arquivo_temp.close()

    conn = sqlite3.connect(arquivo_temp.name)
    conn.execute("PRAGMA foreign_keys = ON")
    with open(schema_path, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()
    return arquivo_temp.name


class _BaseBancoIsolado(unittest.TestCase):
    """Isola vendas.DB_PATH em um arquivo temporário a cada teste."""

    def setUp(self):
        self._db_path_original = vendas.DB_PATH
        self._db_temp = _criar_banco_temporario()
        vendas.DB_PATH = self._db_temp

    def tearDown(self):
        vendas.DB_PATH = self._db_path_original
        if os.path.exists(self._db_temp):
            try:
                os.remove(self._db_temp)
            except PermissionError:
                pass


class TestFormatoCPFCNPJ(unittest.TestCase):
    """Testes de formatação automática de CPF/CNPJ."""

    def test_cpf_11_digitos(self):
        self.assertEqual(formatar_cpf_cnpj("12345678900"), "123.456.789-00")

    def test_cnpj_14_digitos(self):
        self.assertEqual(formatar_cpf_cnpj("12345678000190"), "12.345.678/0001-90")

    def test_valor_invalido(self):
        self.assertEqual(formatar_cpf_cnpj("12345"), "12345")

    def test_string_vazia(self):
        self.assertEqual(formatar_cpf_cnpj(""), "")


class TestVendaBasica(_BaseBancoIsolado):
    """Testes de vendas básicas e validações."""

    def test_buscar_produto_existente(self):
        produto = buscar_produto(1)
        self.assertIsNotNone(produto)
        self.assertEqual(produto[0], 1)

    def test_buscar_produto_inexistente(self):
        self.assertIsNone(buscar_produto(9999))

    def test_venda_sucesso_um_item(self):
        ok, msg = realizar_venda(1, [(1, 1)])
        self.assertTrue(ok)
        self.assertEqual(msg, "Venda realizada com sucesso")

    def test_venda_sucesso_varios_itens(self):
        ok, msg = realizar_venda(1, [(1, 2), (2, 1), (5, 3)])
        self.assertTrue(ok)
        self.assertEqual(msg, "Venda realizada com sucesso")

    def test_validar_venda_cliente_inexistente(self):
        ok, msg = validar_venda(9999, [(1, 1)])
        self.assertFalse(ok)
        self.assertEqual(msg, "Cliente não encontrado!")

    def test_validar_venda_sem_itens(self):
        ok, msg = validar_venda(1, [])
        self.assertFalse(ok)
        self.assertEqual(msg, "A venda deve conter pelo menos um item.")

    def test_validar_venda_produto_inexistente(self):
        ok, msg = validar_venda(1, [(9999, 1)])
        self.assertFalse(ok)
        self.assertIn("Produto não encontrado", msg)

    def test_validar_venda_estoque_insuficiente(self):
        ok, msg = validar_venda(1, [(3, 100)])
        self.assertFalse(ok)
        self.assertIn("Estoque insuficiente", msg)

    def test_validar_venda_quantidade_invalida(self):
        ok, msg = validar_venda(1, [(1, 0)])
        self.assertFalse(ok)
        self.assertIn("Quantidade inválida", msg)

    def test_validar_venda_valida(self):
        ok, msg = validar_venda(1, [(1, 1)])
        self.assertTrue(ok)
        self.assertEqual(msg, "OK")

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
        estoque_antes = buscar_produto(3)[3]
        realizar_venda(1, [(3, 1000)])
        estoque_depois = buscar_produto(3)[3]
        self.assertEqual(estoque_antes, estoque_depois)

    def test_baixa_estoque_apos_venda(self):
        estoque_antes = buscar_produto(1)[3]
        realizar_venda(1, [(1, 2)])
        estoque_depois = buscar_produto(1)[3]
        self.assertEqual(estoque_depois, estoque_antes - 2)

    def test_calcular_total(self):
        self.assertEqual(calcular_total([(10.0, 2), (5.0, 3)]), 35.0)


class TestCadastroCliente(_BaseBancoIsolado):
    """Testes de cadastro e busca de cliente."""

    def test_cadastro_sucesso(self):
        self.assertTrue(cadastrar_cliente("Novo Cliente", "11.111.111/0001-11"))

    def test_cadastro_duplicado(self):
        cadastrar_cliente("Cliente 1", "22.222.222/0001-22")
        self.assertFalse(cadastrar_cliente("Cliente 2", "22.222.222/0001-22"))

    def test_buscar_cliente_existente(self):
        cliente = buscar_cliente(1)
        self.assertIsNotNone(cliente)
        self.assertEqual(cliente[1], "Maria Silva")

    def test_buscar_cliente_inexistente(self):
        self.assertIsNone(buscar_cliente(9999))


class TestNotaFiscal(_BaseBancoIsolado):
    """Testes de emissão e consulta de nota fiscal."""

    def test_emitir_nota_fiscal_sucesso(self):
        ok, _ = realizar_venda(1, [(1, 1)])
        self.assertTrue(ok)
        venda_id = buscar_vendas_cliente(1)[0][0]
        ok, numero_nota = emitir_nota_fiscal(venda_id)
        self.assertTrue(ok)
        self.assertIsInstance(numero_nota, int)
        self.assertGreater(numero_nota, 0)

    def test_nota_fiscal_duplicada(self):
        ok, _ = realizar_venda(1, [(1, 1)])
        self.assertTrue(ok)
        venda_id = buscar_vendas_cliente(1)[0][0]
        emitir_nota_fiscal(venda_id)
        ok, msg = emitir_nota_fiscal(venda_id)
        self.assertFalse(ok)
        self.assertIn("já emitida", msg)

    def test_nota_fiscal_venda_inexistente(self):
        ok, msg = emitir_nota_fiscal(9999)
        self.assertFalse(ok)
        self.assertIn("não encontrada", msg)

    def test_obter_dados_nota_fiscal(self):
        ok, _ = realizar_venda(1, [(1, 2), (3, 1)])
        self.assertTrue(ok)
        venda_id = buscar_vendas_cliente(1)[0][0]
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
        ok, _ = realizar_venda(1, [(1, 1)])
        self.assertTrue(ok)
        vendas_lista = buscar_vendas_cliente(1)
        self.assertEqual(len(vendas_lista), 1)
        self.assertIsNone(vendas_lista[0][3])
        emitir_nota_fiscal(vendas_lista[0][0])
        vendas_atualizadas = buscar_vendas_cliente(1)
        self.assertIsNotNone(vendas_atualizadas[0][3])


class TestTransacaoIntegridade(_BaseBancoIsolado):
    """Testes de integridade de transação (commit/rollback)."""

    def test_venda_atomica(self):
        ok, msg = realizar_venda(1, [(1, 1), (3, 5)])
        self.assertFalse(ok)
        self.assertIn("Estoque insuficiente", msg)
        self.assertEqual(buscar_produto(1)[3], 18)

    def test_venda_com_item_valido_reduz_estoque(self):
        estoque_antes_prod1 = buscar_produto(1)[3]
        estoque_antes_prod2 = buscar_produto(2)[3]
        realizar_venda(1, [(1, 2), (2, 3)])
        self.assertEqual(buscar_produto(1)[3], estoque_antes_prod1 - 2)
        self.assertEqual(buscar_produto(2)[3], estoque_antes_prod2 - 3)


class TestConsultasBanco(_BaseBancoIsolado):
    """Testes de estrutura e consultas diretas ao banco."""

    def test_tabela_notafiscal_existe(self):
        conn = sqlite3.connect(vendas.DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='NotaFiscal'")
        resultado = cursor.fetchone()
        conn.close()
        self.assertIsNotNone(resultado)

    def test_estoque_minimo_coluna_existe(self):
        conn = sqlite3.connect(vendas.DB_PATH)
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(Produtos)")
        colunas = [col[1] for col in cursor.fetchall()]
        conn.close()
        self.assertIn("estoque_minimo", colunas)

    def test_consulta_estoque_critico(self):
        conn = sqlite3.connect(vendas.DB_PATH)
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