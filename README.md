# Iaso
Iaso é uma aplicação orientada a objetos, aplicando conceitos avançados de POO, separação de responsabilidades com padrão MVC, persistência de dados utilizando o DAO e banco de dados relacional com duas tabelas relacionadas contendo CRUD completo.

Utilizando Python com sqlite3 da biblioteca padrão, sem dependências. A interface será em console estilizado. As duas tabelas relacionadas serão material e requisicao (1:N), cada uma com CRUD completo. A regra de negócio fica no Controller: requisitar baixa o estoque, e cancelar ou excluir devolve.

O projeto está em hospital_requisicoes.zip. Devido ao uso do Python com o SQLite que já vem nele, não há nada para instalar.
Para rodar: python main.py, de dentro da pasta (precisa do Python 3.10 ou superior). O banco hospital.db é criado sozinho, com 4 materiais de exemplo.

## Estrutura
- **main.py**:                    monta as dependências e inicia a View
- **model/entidades.py**:         Material, Requisicao e exceções do domínio
- **model/dao.py**:               Banco (conexão e transações), DAO genérico, MaterialDAO, RequisicaoDAO
- **controller/controladores.py**:  MaterialController, RequisicaoController (regras de negócio)
- **view/console.py**:            console estilizado (cores, tabelas, menus)
- **tests/test_app.py**:          testes de CRUD, regras e fluxo da tela

## Banco e CRUD
São duas tabelas relacionadas, material e requisicao, com requisicao.material_id como chave estrangeira (ON DELETE RESTRICT). Cada tabela tem Criar, Listar, Atualizar e Excluir completos, e há restrições CHECK e UNIQUE no próprio banco.

## Padrões aplicados
- **MVC**: a View só lê e exibe, o Controller nunca usa print nem input, e o Model não conhece a tela.
- **DAO**: todo SQL e toda conexão ficam em model/dao.py. O CRUD é escrito uma vez só, na classe genérica DAO, e cada subclasse só diz como converter linha em entidade e vice-versa.
- **POO avançada88: classe abstrata, genéricos, dataclass com validação, exceções próprias, injeção de dependência (as peças são ligadas só no main.py) e transação aninhável como gerenciador de contexto.

## Regras de negócio no Controller
- Requisitar baixa o estoque e recusa quando o estoque é insuficiente.
- Só requisições pendentes podem ser editadas, e uma requisição finalizada não muda de status.
- Cancelar uma requisição, ou excluir uma pendente, devolve o estoque.
- Material com requisições não pode ser excluído.
- Tudo isso acontece dentro de transação: se algo falhar, nada fica pela metade.
