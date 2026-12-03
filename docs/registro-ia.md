# Registro de uso da IA

## Planejamento e preparação do ambiente

| Item | Registro |
|---|---|
| Necessidade | Planejar o sistema e preparar o ambiente de desenvolvimento |
| Uso da IA | Pedi requisitos, regras, fluxos, telas e banco; depois, os passos para criar o ambiente e o repositório |
| Sugestão recebida | Lista de RF/RN, diagramas, escopo; Flask, venv, .gitignore e .env |
| Decisão do aluno | o tema, o aviso de adiantamento por mensagem pronta, o limite de 12 anos e a mudança do cancelamento para o profissional. |
| Teste | A IA sugeriu o Python 3.13 por compatibilidade com o AlwaysData; conferi com py -3.13 --version e python --version dentro do venv 
"Rodei python run.py e abri / e /teste-banco no navegador, que mostraram o texto e a contagem de serviços (0)".
 Rodei flask --app run criar-admin. O SELECT mostrou um hash scrypt e não a senha. A senha curta foi recusada e o e-mail repetido também.
 Cinco testes no navegador: acesso sem login, senha errada, e-mail inexistente, login correto e sair.
 testes do cadastro de serviço:Cadastre "Corte masculino", 40, 45,00, 5. Deve aparecer na lista.
Clique em Editar, mude o preço e salve.
Clique em Inativar.
Os testes de dados inválidos: nome vazio, duração 0, preço -5 e nome repetido.
o que decidiu sobre as validações extras e o teste (principalmente o do profissional comum sem permissão)|