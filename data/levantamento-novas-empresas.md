# Levantamento de empresas novas — Campinas e região (2026-12-09)

Pesquisa pedida pelo Pedro para ampliar a lista. **Nenhum scraper foi criado**: escolha quais entram.
Critérios: vaga de tecnologia na RMC (ou bem perto: Jundiaí, Sorocaba, Piracicaba, Atibaia), empresa boa/grande,
e **preferência por site próprio de carreiras ("trabalhe conosco") em vez de Gupy**.

Fontes usadas: as APIs dos próprios ATS (Workday, Recruitee, Greenhouse e Lever, consultadas hoje), o portal agregador da Gupy
(busquei 26 termos de TI em 19 cidades e achei 126 vagas tech) e buscas na web (Indeed, The Muse e notícias, sem data garantida).
Já excluí tudo o que tem scraper ou estava no PDF.

---

## A — Site próprio, tecnologia forte na região ⭐

| Empresa | Cidade | Portal (ATS) | Evidência de vaga tech | Obs. |
|---|---|---|---|---|
| **Eaton** | Valinhos | site próprio Eaton (ATS **a confirmar**: o Workday `eaton/Eaton_Careers` deu 422) | Eng. de Software Embarcado, IT System Architect (web apps, híbrido), Eng. de Software/Scrum Master, Eng. de Hardware — todas em Valinhos (The Muse) | Centro de engenharia de veículos em Valinhos. Melhor candidata nova |
| **Kyndryl** (ex-infra IBM) | Hortolândia | kyndryl.com/careers (ATS **a confirmar**: o palpite Workday deu 0) | Mainframe z/OS, Storage Lead, IMS DBA, SAP Basis, Service Coordinator — Hortolândia (Indeed: ~26 vagas) | Herdou o campus da IBM Hortolândia; volume alto de infra |
| **CPqD** | Campinas | **Recruitee** `cpqd.recruitee.com` — API pública `/api/offers/` ✅ testada | Hoje só 2 vagas (estágio 2027 fechou em 20/11); historicamente 40–70 vagas de IA/ML/ciber | Scraper trivial (JSON). Vale pelo histórico |
| **CNPEM** (Sirius/LNLS) | Campinas | WordPress próprio `pages.cnpem.br/trabalheconosco` (categoria `efetivo`) | Eng. de Desenvolvimento Tecnológico (FPGA), Analista de Desenv. Tecnológico, arquitetura de dados/software | Centro de pesquisa federal (OS), CLT. Separar bolsas/pós-doc |
| **Siemens** | Jundiaí | `jobs.siemens.com` (Avature) | Dev RPA Pleno, Dev de Soluções Digitais Jr (Python/Snowflake/dbt), Líder técnico de telecom — Jundiaí | Jundiaí fica fora da RMC; precisa ampliar o filtro de cidades |
| **Caterpillar** | Piracicaba | **Workday** `cat.wd5` / `CaterpillarCareers` ✅ testado | 5 vagas regionais hoje: Business Insights Analyst, Business Process Analyst (+ PcD), Manufacturing Project Eng. | Mais dados/BI do que dev. Piracicaba também está fora da RMC |
| **Matera** | Campinas (sede) | portal atual **não confirmado** (era Kenoby, que a Gupy comprou) | Fintech de core bancário/Pix; já abriu levas de 40 a 100+ vagas de TI | Precisa achar o portal atual |

## B — Site próprio, mas tech fraco ou limítrofe na região

| Empresa | Cidade | Portal (ATS) | O que achei |
|---|---|---|---|
| Thomson Reuters | Campinas | **Workday** `thomsonreuters.wd5` / `External_Career_Site` ✅ | 7 vagas que citam Campinas, quase todas de **suporte** do software Domínio (folha/fiscal) |
| PwC | Campinas | **Workday** `pwc.wd3` / `Global_Experienced_Careers` ✅ | 4 regionais: auditoria/tributos + 1 **Gerente SAP SD** (Piracicaba) |
| EY | Campinas | `careers.ey.com` (SuccessFactors) | Consultor Sr Supply Chain (Tech Planning), Auxiliar de Projetos de TI |
| Deloitte | Campinas | site próprio | escritório em Campinas; não vi vaga tech específica |
| Mahle | Jundiaí (centro tecnológico) | `jobs.mahle.com` | engenharia mecânica/motores; quase nada de software |

## C — Tecnologia forte, mas **só Gupy**

Todas confirmadas hoje no portal da Gupy (número de vagas tech na região entre parênteses).

| Empresa | Cidade | Vagas de exemplo |
|---|---|---|
| **SiDi** (instituto de P&D) | Campinas | (3) Dev Cloud Frontend/Backend, Estágio em Dev de Software |
| **Padtec** (óptica/telecom) | Campinas | (4) Dev de Sistemas Ópticos, Dev de Eletrônica SR |
| **Stefanini** (matriz) | Jaguariúna | (4) Dev .NET/Dynamics/Azure Jr e Pl, Suporte |
| **Zilia Technologies** (ex-SMART Modular) | Atibaia | (1) Eng. de Software de Teste — Semicondutores |
| **Arcor** | Campinas | (2) Analista e Coordenador de Dados e IA |
| Michelin Connected Fleet | Campinas | (1) Especialista em Processos e Sistemas |
| Montreal Tecnologia | Jundiaí | (2) Dev .NET MAUI, Arquiteto de Software Sr |
| Elgin | Hortolândia | (1) Suporte de TI Pl |
| Topaz | Indaiatuba | (1) Analista de Qualidade de Software |
| Hitss (Claro) | Campinas | (2) Analista de Dados, Arquiteto DevOps |
| Stine Sementes | Campinas | (2) Gerente de TI, Analista de Dados |

Também há Flex (Sorocaba e Jaguariúna, com vagas de Analista de Software e de Teste no Indeed). O portal dela não foi confirmado: o palpite Workday `flextronics/Careers` deu 0.

## Descartadas / sem sinal

| Empresa | Motivo |
|---|---|
| Accenture | nenhuma vaga em Campinas (só Barueri/SP) |
| Hyundai (Piracicaba) | única vaga de TI (Mobis) encerrada; resto é fábrica (VAGAS.com) |
| Stone | Greenhouse `stone`, 160 vagas, todas em SP capital |
| Encora (ex-Daitan) | nada encontrado em Campinas |
| Jabil, HPE, DXC, Medtronic | Workday sem vagas na região |

---

## ✅ Scrapers criados (2026-12-09)

Decisões do Pedro:
- **Região:** RMC + Jundiaí, Sorocaba e Piracicaba (`eh_regiao`). Atibaia ficou de fora, então a Zilia saiu.
- **Remotas:** vagas remotas no Brasil entram em todas as empresas.
- **Empresas fracas:** entram, mas só com vagas de TI.
- **Gupy:** as empresas que só anunciam na Gupy também entram.
- **Banco de talentos:** fica de fora em todas.

| Scraper | Fonte | Regra | Vagas no 1º run |
|---|---|---|---|
| Kyndryl | Avature `kyndryl.avature.net` (feed RSS por cidade + detalhe) | tudo (empresa de TI) | 15 |
| Siemens | Avature `jobs.siemens.com` (feed por cidade + detalhe) | TI (título ou "Field of work") | 2 |
| Eaton | Eightfold `eaton.eightfold.ai/api/pcsx/search`, location=Brazil | TI | 0 (8 no Brasil, nenhuma tech na região) |
| CPqD | Recruitee `cpqd` | tudo | 1 |
| CNPEM | Gupy `cnpem` (o site "trabalhe conosco" redireciona pra lá) | TI ou engenharia/eletrônica/FPGA | 0 |
| Matera | inhire `matera` | tudo | 1 |
| Caterpillar | Workday `cat` / Brazil | TI + "insights/analytics" | 2 |
| Flex | Workday `flextronics` / Brazil | TI | 0 (Brasil hoje só tem Manaus) |
| PwC | Workday `pwc`, facetas Campinas/Piracicaba | TI | 2 |
| Thomson Reuters | Workday `thomsonreuters` / Brazil (detalha cada vaga: a listagem não traz o local) | TI | 0 (Campinas = suporte do software Domínio) |
| EY | SuccessFactors clássico `careers.ey.com`, busca por cidade | TI | 0 (26 em Campinas, todas de auditoria/tributos) |
| Mahle | SuccessFactors clássico `careers.mahle.com`, país BR | TI | 1 |
| SiDi, Padtec, Stefanini, Montreal, Topaz, Hitss | Gupy | tudo (empresas de tech) | 13, 12, 64, 12, 14, 25 |
| Arcor, Elgin, Stine, Michelin Connected Fleet | Gupy | TI | 2, 1, 2, 1 |

**Não feita:** Deloitte. A página de carreiras do Brasil carrega as vagas por JavaScript, e não encontrei a fonte: VAGAS.com,
Gupy e o Avature global não têm vagas do Brasil.

**Avisos:**
- O feed do Avature corta em 20 itens; o scraper avisa no log quando bate o limite.
- A Stefanini traz muitas vagas remotas, cerca de 60 por dia.
