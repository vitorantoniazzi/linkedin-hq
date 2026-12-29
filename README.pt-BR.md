# LinkedIn HQ

**Sete agentes conectados que cuidam do seu LinkedIn pelo Claude, em português ou inglês.** Eles estudam seu perfil, acompanham o que importa na sua área, encontram quem é referência nela, escrevem na sua voz e ajudam sua rede a crescer. Perguntam antes de escrever, e nada sai sem você.

[Read in English](README.md)

![O painel do LinkedIn HQ, com o gerente no centro e os agentes em volta](assets/panel-pt.png)

## Instalar

**O jeito fácil:** mande isto no Claude Code, e ele faz o resto:

> Instala este plugin para mim e começa as perguntas: https://github.com/vitorantoniazzi/linkedin-hq

**Ou rode você.** É um comando com três partes: adicionar, instalar e `start`. **Sem o `start`, a instalação não terminou**: o plugin vem vazio até as primeiras respostas, e o `start` começa as perguntas ali mesmo, sem reiniciar nem abrir outra sessão. Funciona igual quando é uma pessoa que roda e quando é o Claude.

```bash
claude plugin marketplace add vitorantoniazzi/linkedin-hq && claude plugin install linkedin-hq@linkedin-hq && python3 "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/plugins/marketplaces/linkedin-hq/scripts/hq.py" start
```

- **O Claude rodou:** o `start` mostra em `do_now` a pergunta a fazer agora, nesta conversa. Detalhes em [INSTALL.md](INSTALL.md).
- **Uma pessoa rodou, no terminal:** o `start` abre o Claude na primeira pergunta. Acrescente `--app` para usar o aplicativo do Mac.

Nos dois casos, todo mundo começa do mesmo ponto, vazio, e acontece isto:

1. **Perguntas.** Primeiro o idioma, depois quem é você, com quem quer falar e como escreve. Pode parar e continuar com `/linkedin-hq:setup`.
2. **Painel.** Abre logo após a primeira resposta, ao lado da conversa (no terminal, abre no navegador), e se preenche sozinho a cada resposta.
3. **Fixar.** No fim, ou pelo botão **Fixar painel**: um chat fixado na barra lateral do Claude ou, no Mac, um aplicativo que abre o painel com um clique.

O Claude pode perguntar se você confia na pasta e pedir permissão para rodar o `hq.py`, que guarda as respostas. É esperado: você decide, e pode marcar para não perguntar de novo.

Para atualizar: `claude plugin marketplace update linkedin-hq && claude plugin update linkedin-hq@linkedin-hq`.

### Requisitos

Você precisa do Claude Code e do Python 3.9 ou mais novo. Não há mais nada para instalar. Testado no macOS. A publicação direta pela API do LinkedIn é opcional e ainda não foi testada com uma conta real.

## O que dá para pedir

| Diga, ou digite | O que acontece |
|---|---|
| "Escreve um post" `/linkedin-hq:post` | Pergunta tema, idioma, público, tom e objetivo, e a história real por trás. Só então escreve. |
| "O que está rolando na minha área?" `/linkedin-hq:radar` | Notícias, estudos e debates com fonte e data, e um ângulo que você pode defender. |
| "Quem são as referências?" `/linkedin-hq:people` | Quem seguir e quem conhecer, com a prova do porquê, e depois comentários e convites pessoais. |
| "Abre o painel aqui" `/linkedin-hq:panel` | O painel ao lado da conversa, que fica fixada na barra lateral. Os botões dele respondem nessa conversa. |
| "O que eu posto?" `/linkedin-hq:ideas` | Temas do seu perfil, das perguntas dos seus leitores, do radar e dos seus resultados, na ordem do seu gosto. Edite, guarde ou descarte, e veja uma prévia antes de qualquer post ser escrito. |
| "Analisa meu perfil" `/linkedin-hq:xray` | Foto, capa, título, Sobre, experiência e posts: nota com provas, textos reescritos e plano de 30 dias. |
| `/linkedin-hq:startwork` | A rotina da manhã: cada agente que tem trabalho faz o seu, na ordem certa. |
| `/linkedin-hq:handoff` | O fechamento do dia: o que saiu, o que voltou, o que aprender. |
| "Automatiza isso" `/linkedin-hq:automations` | Rotinas agendadas no seu computador e, se você conectar, publicação dos posts aprovados. |
| "E agora?" `/linkedin-hq:hq` | O melhor próximo passo. |

## Como um agente alimenta o outro

```mermaid
flowchart LR
  P[Análise de perfil] -- "temas, palavras-chave" --> I(("Banco de ideias"))
  T[Radar de assuntos] -- "assuntos com fonte" --> I
  I --> G[Redação]
  G -- "post publicado" --> C[Conversas]
  R[Busca de referências] -- "referências e pares" --> N[Expansão da rede]
  C -- "quem comentou bem" --> N
  C -- "perguntas dos leitores" --> I
  C -- "conversas" --> A[Análise de crescimento]
  N -- "convites aceitos" --> A
  A -- "aprendizados" --> I
```

O Gerente de LinkedIn comanda o time. Quando um agente termina, o `hq.py next` calcula pelos dados quem tem trabalho agora. Assim, um assunto novo vira post, um bom comentário nele vira conexão e a pergunta de um leitor vira seu próximo post. Suas edições também ficam guardadas: o Ghostwriter vê como você mudou os rascunhos anteriores.

## Você decide

Todo texto espera em uma fila. Aprove, edite, peça ajuste, agende ou recuse, pelo chat ou pelo painel (`"abre o painel"`, em http://localhost:4517).

Estas regras são código, não pedidos ao modelo:
- nenhum post sem as suas respostas sobre idioma, público, tom e objetivo;
- nenhum convite parecido com outro ou com cara de venda, e só um por pessoa;
- limite semanal de convites e diário de comentários; quem pede para parar não é mais abordado;
- assunto do radar exige fonte recente, pessoa exige prova, nota do raio-x exige evidência;
- só texto aprovado do seu próprio perfil pode ser aplicado pelo navegador, e o que havia antes é guardado primeiro;
- só post aprovado pode ser publicado. Não existe código aqui que envie mensagens, convites, comentários ou reações.

A ordem das ideias também é conta, não palpite: ela soma o que você publicou, aprovou, guardou, editou e descartou. Cada ideia diz por que está ali, e você pode mudar o peso de qualquer tema no painel.

Números que não estão na sua memória são sinalizados antes de você aprovar. Os limites ficam em [`config/rulebook.json`](config/rulebook.json); coloque os seus em `~/linkedin-hq/rulebook.json`.

## Conectar ao LinkedIn

Funciona sem conexão nenhuma. Tudo abaixo é opcional.

| Opção | Oferece | Atenção |
|---|---|---|
| Seu navegador, com Claude in Chrome | lê o seu próprio perfil e seus posts e, se você quiser, digita os textos do perfil que você aprovou | só quando você pede; usa a sua conta, e o LinkedIn desencoraja automação |
| [Cópia dos seus dados](https://www.linkedin.com/mypreferences/d/download-my-data) | perfil, cargos, competências, recomendações e seus posts | oficial; demora a chegar; mensagens e contatos nunca são lidos |
| Token da API oficial | publica seus posts de texto aprovados, no horário | você cria um app no LinkedIn e cola o token no painel; vale cerca de 60 dias; o painel precisa estar aberto na hora; não lê seu perfil |
| Conector Apify | comentários de posts públicos | pago por uso |
| Um servidor MCP de LinkedIn | perfis e caixa de entrada | usa a sua sessão, e o LinkedIn pode restringir contas automatizadas |

Ele não prospecta: sem leads, sem mensagens de venda, sem funil.

## Privacidade

Seus dados ficam em `~/linkedin-hq`, no seu computador. Não há servidor nem telemetria. O que os agentes leem é processado pelo Claude, como tudo nas suas sessões. O painel só responde à sua máquina. Para apagar tudo, exclua essa pasta.

O uso é responsabilidade sua: siga os termos do LinkedIn e a lei de proteção de dados que vale para você, como LGPD ou GDPR, ao guardar notas sobre pessoas.

## Ver a demonstração

```bash
git clone https://github.com/vitorantoniazzi/linkedin-hq && cd linkedin-hq
python3 scripts/demo.py pt
```

Abra http://localhost:4518. Todas as pessoas são fictícias.

## Bom saber

- A nota do raio-x é um critério deste projeto. Ela mede o quanto o perfil está pronto para ser encontrado, não a posição na busca.
- As rotinas agendadas precisam do computador ligado. Imagens, carrosséis, vídeos e enquetes são publicados à mão.
- Sem vínculo com o LinkedIn.

## Desenvolver

O [CLAUDE.md](CLAUDE.md) explica a estrutura. Use `claude --plugin-dir .` para experimentar mudanças e `python3 -m unittest discover -s tests` para testar.

Licença MIT.
