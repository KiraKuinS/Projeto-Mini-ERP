import unittest
import sys
import os

# Garante que o diretório src esteja no caminho de importação
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from vendas import (
    realizar_venda,
    validar_venda,
    buscar_produto,
    buscar_cliente,
    cadastrar_cliente,
)


class TestVendas(unittest.TestCase):
    """Testes automatizados para o módulo de vendas."""

    def test_buscar_produto_existente(self):
        """Deve retornar os dados do produto quando o ID existe."""
        produto = buscar_produto(1)
        self.assertIsNotNone(produto)
        self.assertEqual(produto[0], 1)

    def test_buscar_produto_inexistente(self):
        """Deve retornar None quando o ID do produto não existe."""
        produto = buscar_produto(9999)
        self.assertIsNone(produto)

    def test_buscar_cliente_existente(self):
        """Deve retornar os dados do cliente quando o ID existe."""
        cliente = buscar_cliente(1)
        self.assertIsNotNone(cliente)
        self.assertEqual(cliente[0], 1)

    def test_buscar_cliente_inexistente(self):
        """Deve retornar None quando o ID do cliente não existe."""
        cliente = buscar_cliente(9999)
        self.assertIsNone(cliente)

    def test_cadastrar_cliente_sucesso(self):
        """Deve cadastrar um cliente com CPF/CNPJ único."""
        resultado = cadastrar_cliente("Cliente Teste", "11.111.111/0001-11")
        self.assertTrue(resultado)

    def test_cadastrar_cliente_duplicado(self):
        """Deve recusar cadastro com CPF/CNPJ já existente."""
        # Primeiro cadastra
        cadastrar_cliente("Cliente Duplicado", "22.222.222/0001-22")
        # Tenta cadastrar novamente com o mesmo CPF/CNPJ
        resultado = cadastrar_cliente("Outro Nome", "22.222.222/0001-22")
        self.assertFalse(resultado)

    def test_validar_venda_cliente_inexistente(self):
        """Deve retornar 'Cliente não encontrado!' para cliente inválido."""
        ok, msg = validar_venda(9999, [(1, 1)])
        self.assertFalse(ok)
        self.assertEqual(msg, "Cliente não encontrado!")

    def test_validar_venda_sem_itens(self):
        """Deve rejeitar venda sem itens."""
        ok, msg = validar_venda(1, [])
        self.assertFalse(ok)
        self.assertEqual(msg, "A venda deve conter pelo menos um item.")

    def test_validar_venda_produto_inexistente(self):
        """Deve rejeitar venda com produto inexistente."""
        ok, msg = validar_venda(1, [(9999, 1)])
        self.assertFalse(ok)
        self.assertIn("Produto não encontrado", msg)

    def test_validar_venda_estoque_insuficiente(self):
        """Deve rejeitar venda com quantidade maior que o estoque."""
        # Produto 3 tem estoque 4 (segundo o schema)
        ok, msg = validar_venda(1, [(3, 100)])
        self.assertFalse(ok)
        self.assertIn("Estoque insuficiente", msg)

    def test_validar_venda_quantidade_invalida(self):
        """Deve rejeitar quantidade zero ou negativa."""
        ok, msg = validar_venda(1, [(1, 0)])
        self.assertFalse(ok)
        self.assertIn("Quantidade inválida", msg)

    def test_validar_venda_valida(self):
        """Deve aprovar venda com cliente válido, produto válido e estoque suficiente."""
        ok, msg = validar_venda(1, [(1, 1)])
        self.assertTrue(ok)
        self.assertEqual(msg, "OK")

    def test_realizar_venda_sucesso_varios_itens(self):
        """Deve realizar venda com vários itens e dar baixa no estoque."""
        ok, msg = realizar_venda(1, [(1, 1), (2, 1)])
        self.assertTrue(ok)
        self.assertEqual(msg, "Venda realizada com sucesso")

    def test_realizar_venda_estoque_insuficiente_nao_altera_dados(self):
        """Deve rejeitar venda e não alterar nenhum dado quando estoque é insuficiente."""
        produto_antes = buscar_produto(3)
        estoque_antes = produto_antes[3]

        ok, msg = realizar_venda(1, [(3, 1000)])
        self.assertFalse(ok)

        produto_depois = buscar_produto(3)
        estoque_depois = produto_depois[3]
        self.assertEqual(estoque_antes, estoque_depois)

    def test_realizar_venda_cliente_inexistente_nao_altera_dados(self):
        """Deve rejeitar venda quando cliente não existe."""
        ok, msg = realizar_venda(9999, [(1, 1)])
        self.assertFalse(ok)
        self.assertEqual(msg, "Cliente não encontrado!")

    def test_calcular_total(self):
        """Deve calcular corretamente o total da venda."""
        from vendas import calcular_total
        total = calcular_total([(10.0, 2), (5.0, 3)])
        self.assertEqual(total, 35.0)  # 10*2 + 5*3 = 35


if __name__ == "__main__":
    unittest.main()