# Guia de Roteirização Dinâmica & Banco de Ganchos (`editor-video-tarkov`)

Banco com **100 matrizes de ganchos (`10` famílias)** em `referencias/hooks.json`, adaptáveis a qualquer nicho: curiosidades, tecnologia, negócios, saúde, educação, games, finanças, true crime, tutoriais e storytelling.

Consulta via CLI:
```bash
python scripts/tarkov.py ganchos --listar-familias
python scripts/tarkov.py ganchos --familia "Contra-intuitivo" --top 10
python scripts/tarkov.py ganchos --busca "diferença"
```

---

## 1. A Fórmula Campeã de Abertura (`0–8s`: Ponto Alto + Dupla Camada)

O gancho que mais segura retenção em vídeos narrados (`45s–2m`) combina **duas matrizes em sequência** sobre a imagem mais forte do vídeo (o "Ponto Alto"):

1. **Frase 1 (`0–3.5s`) · Quebra de Crença (Família 1):**
   - Nega o que todo mundo acha que está vendo.
   - *Fórmula:* `"Isso que você está vendo não é [o que todo mundo pensa]."`
   - *Exemplo:* *"Esse prédio **não é** uma fábrica abandonada, como você sempre achou."*
2. **Frase 2 (`3.5–8s`) · Pergunta que Fisga + Prova Escondida (Família 2):**
   - Abre um loop duplo impossível de ignorar.
   - *Fórmula:* `"E se eu te disser que na verdade é [revelação absurda], e que [detalhe escondido] prova isso?"`
   - *Exemplo:* *"E se eu te disser que ele pertenceu a um **bilionário**, e que a **prova** estava na foto de 1998 o tempo todo?"*

---

## 2. As 10 Famílias do Banco e Como Adaptá-las

| Família | Melhor uso | Adaptação pronta |
|---|---|---|
| **1. Contra-intuitivo / Quebra de crença** | Desmentir mitos, revelar a verdade por trás de algo famoso | *"O [objeto/pessoa famosa] não é o que você pensa. O verdadeiro segredo está em [outro lugar]."* |
| **2. Pergunta que fisga** | Mistérios, bastidores, "por que isso acontece?" | *"E se [mistério] não for acaso, e sim [conexão secreta]?"* |
| **3. Antes e depois / Comparação** | Evolução, rumor vs confirmado (casar com `split_50_50`) | *"De um lado [antes], do outro [depois]. A diferença assusta."* |
| **4. Lista / Número** | Segredos, erros, ferramentas, passos | *"3 detalhes que 99% das pessoas nunca notaram em [tema]."* |
| **5. O erro comum** | O que todo mundo faz errado | *"Fazer [ação comum] é o pior erro que você pode cometer em [contexto]."* |
| **6. Provocação / Callout** | Opiniões fortes, detalhes que passaram batido | *"Você passou na frente disso mil vezes e nunca reparou em [detalhe]."* |
| **7. Novidade / Tendência** | Notícias, vazamentos, descobertas recentes | *"Acabaram de ligar os pontos sobre [tema] e isso muda tudo o que a gente achava."* |
| **8. Promessa de atalho** | Guias rápidos, truques, localização | *"O caminho exato para [resultado] em menos de 2 minutos."* |
| **9. Dor nomeada em 2ª pessoa** | Frustração clássica da audiência | *"Você tentou [coisa] por anos e achou que era impossível."* |
| **10. Confissão / Bastidor** | História pessoal do criador | *"Eu achei que [crença], até descobrir [virada]."* |

---

## 3. Regras de Ouro de Roteiro + Motion (Anti-Tédio em Vídeos de 1m a 2m)

1. **Regra da Congruência Visual Literal:**
   - Se o roteiro fala **"3 pontos"**, a tela mostra **exatamente 3 pontos** (`triangulacao_mapa`), nunca 4 caixas genéricas.
   - Se o roteiro fala **"de um lado X, do outro Y"**, a cena usa **`split_50_50`**.
   - Se o roteiro cita um **cartaz, documento ou celular**, a cena usa **`wide_frame`** para o espectador conseguir ler a prova.
2. **Micro-recompensas a cada `15–20s`:**
   - Em vídeos de `90s–120s`, nunca entregue só contexto frio por mais de `20s`. Plante mini-revelações escalonadas (Ato 1 → Ato 2 → Ato 3 → Ato 4 → clímax final).
3. **Costura de loop no final:**
   - Termine a última frase num conector suspenso (`"...porque à primeira vista"`, `"...mas quase ninguém sabe"`, `"...e tudo faz sentido quando você vê que"`) que emende gramaticalmente na primeira palavra do gancho.