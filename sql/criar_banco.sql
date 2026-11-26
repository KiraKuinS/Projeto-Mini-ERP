BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS "Clientes" (
	"id"	INTEGER,
	"nome"	TEXT NOT NULL,
	"cpf_cnpj"	TEXT NOT NULL UNIQUE,
	PRIMARY KEY("id" AUTOINCREMENT)
);

CREATE TABLE IF NOT EXISTS "Itens_Venda" (
	"id"	INTEGER,
	"venda_id"	INTEGER NOT NULL,
	"produto_id"	INTEGER NOT NULL,
	"quantidade"	INTEGER NOT NULL CHECK("quantidade" > 0),
	"preco_unitario"	REAL NOT NULL,
	PRIMARY KEY("id" AUTOINCREMENT),
	FOREIGN KEY("produto_id") REFERENCES "Produtos"("id"),
	FOREIGN KEY("venda_id") REFERENCES "Vendas"("id")
);

CREATE TABLE IF NOT EXISTS "Produtos" (
	"id"	INTEGER,
	"descricao"	TEXT NOT NULL,
	"preco"	REAL NOT NULL CHECK("preco" >= 0),
	"quantidade_estoque"	INTEGER NOT NULL DEFAULT 0 CHECK("quantidade_estoque" >= 0),
	"estoque_minimo"	INTEGER NOT NULL DEFAULT 5 CHECK("estoque_minimo" >= 0),
	PRIMARY KEY("id" AUTOINCREMENT)
);

CREATE TABLE IF NOT EXISTS "Vendas" (
	"id"	INTEGER,
	"cliente_id"	INTEGER NOT NULL,
	"data_venda"	TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
	"valor_total"	REAL NOT NULL DEFAULT 0,
	PRIMARY KEY("id" AUTOINCREMENT),
	FOREIGN KEY("cliente_id") REFERENCES "Clientes"("id")
);

CREATE TABLE IF NOT EXISTS "NotaFiscal" (
	"id"	INTEGER,
	"venda_id"	INTEGER NOT NULL UNIQUE,
	"numero_nota"	INTEGER NOT NULL,
	"serie"	TEXT NOT NULL DEFAULT '001',
	"chave_acesso"	TEXT,
	"data_emissao"	TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
	"valor_total"	REAL NOT NULL DEFAULT 0,
	"status"	TEXT NOT NULL DEFAULT 'emitida',
	PRIMARY KEY("id" AUTOINCREMENT),
	FOREIGN KEY("venda_id") REFERENCES "Vendas"("id")
);

INSERT INTO "Clientes" VALUES (1,'Maria Silva','123.456.789-00');
INSERT INTO "Clientes" VALUES (2,'Padaria Pão Quente LTDA','12.345.678/0001-90');
INSERT INTO "Clientes" VALUES (3,'Mariana Silva','433.456.754-00');
INSERT INTO "Clientes" VALUES (4,'Mamatuti LTDA','34.345.678/0032-66');
INSERT INTO "Produtos" VALUES (1,'Monster Lata sem açucar',10.0,18,5);
INSERT INTO "Produtos" VALUES (2,'Monster Lata Original',10.0,36,10);
INSERT INTO "Produtos" VALUES (3,'Conti Cola 2L',7.0,4,5);
INSERT INTO "Produtos" VALUES (4,'Conti Cola Zero 2L',7.0,7,3);
INSERT INTO "Produtos" VALUES (5,'Doritos 60g',5.0,4,2);
COMMIT;