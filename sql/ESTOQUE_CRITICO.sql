SELECT descricao, quantidade_estoque, estoque_minimo
FROM Produtos
WHERE quantidade_estoque <= estoque_minimo
ORDER BY quantidade_estoque ASC;