# Configurações do projeto 019Jobs em Campinas
import os
from dotenv import load_dotenv

# Carregar variáveis de ambiente do arquivo .env
_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(dotenv_path=os.path.join(_project_root, ".env"))

# Configurações do banco de dados
DATABASE_CONFIG = {
    "db_file": "src/database/vagas.db",
    "backup_dir": "src/database/backups/"
}

# Configurações de Banco de Dados
DB_FILE = "src/database/vagas.db"

# Configurações dos scrapers
SCRAPER_CONFIG = {
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chromium/118.0.0.0 Chrome/118.0.0.0 Safari/537.36",
    "timeout": 60000,
    "headless": True,
    "delay_min": 0.5,
    "delay_max": 1.5
}


# URLs das empresasbe
EMPRESA_URLS = {
    "Bosch": "https://careers.smartrecruiters.com/BoschGroup/brazil",
    "Cpfl": "https://vagas.cpfl.com.br/search",
    "Ciandt": "https://jobs.lever.co/ciandt",
    "CI&T": "https://jobs.lever.co/ciandt",  # chave usada em SCRAPERS_ATIVOS (alerta de vazios)
    "Johndeere": "https://careers.deere.com/careers?start=0&location=Brazil&pid=137479995061&sort_by=timestamp&filter_include_remote=1",
    "Enforce": "https://job-boards.greenhouse.io/enforce",
    "Dell": "https://enterpriseplatform.dell.com/hcmUI/CandidateExperience/en/sites/careers",
    "Lenovo": "https://jobs.lenovo.com/en_US/careers/SearchJobs/?13036=%5B12016606%5D&13036_format=6621&13037=%5B12019986%5D&13037_format=6622&listFilterMode=1&jobRecordsPerPage=10&",
    "Venturus":"https://venturus.inhire.app/vagas/",
    "Ype": "https://carreirasype.gupy.io/",
    "Kryptus": "https://kryptus.gupy.io/",
    "Sensedia": "https://sensedia.hire.trakstar.com/",
    "Ambevtech": "https://ambevtech.gupy.io/",
    "Kumulus": "https://jobs.quickin.io/kumulus/jobs",
    "Ifood": "https://carreiras.ifood.com.br/jobs/",
    "Ibm": "https://www.ibm.com/br-pt/careers/search?field_keyword_05[0]=Brazil&p=1",
    "Samsung": "https://sec.wd3.myworkdayjobs.com/Samsung_Careers?Location_Country=1a29bb1357b240ab99a2fa755cc87c0e",
    "Motorola": "https://motorolasolutions.wd5.myworkdayjobs.com/Careers?timeType=d6565dafd0ce4473932b0ce1ce9a0307",
    "Eldorado": "https://institutoeldorado.gupy.io/",
    "Huawei": "https://career.huawei.com/reccampportal/la/recruitment.html?as=Experienced&jobType=&country=Brazil&city=",
    "Generalmotors": "https://search-careers.gm.com/pt/cargos/?search=&country=Brazil&pagesize=20#results",
    "Honda": "https://honda.gupy.io/",
    "Toyota": "https://toyota.wd503.myworkdayjobs.com/pt-BR/TLAC?locations=1653f1f75d68011123afd9c942017f55&locations=1653f1f75d680169d1ecbdc6da00593a",
    "Cnhindustrial": "https://join.cnh.com/search/?q=&markerViewed=&carouselIndex=&facetFilters=%7B%22jobLocationCountry%22%3A%5B%22Brasil%22%5D%7D&pageNumber=0",
    "Goodyear": "https://goodyear.wd1.myworkdayjobs.com/GoodyearCareers?locations=8e6033e1c034100168b54cd8fd530000",
    "Tresm": "https://3m.wd1.myworkdayjobs.com/Search?Location_Country=1a29bb1357b240ab99a2fa755cc87c0e",
    # --- Empresas do PDF "Verificação de Empresas em Campinas e Região" (2026-12-08) ---
    "Cadence": "https://cadence.wd1.myworkdayjobs.com/External_Careers",
    "Hp": "https://hp.wd5.myworkdayjobs.com/ExternalCareerSite",
    "Broadcom": "https://broadcom.wd1.myworkdayjobs.com/External_Career",
    "Santander": "https://santander.wd3.myworkdayjobs.com/pt-BR/SantanderCareers",
    "Bayer": "https://bayer.wd103.myworkdayjobs.com/en-US/Bayer_External_Career_Site",
    "Serasa": "https://jobs.smartrecruiters.com/Experian",
    "Syngenta": "https://jobs.syngenta.com/",
    "Dhl": "https://careers.dhl.com/global/en/search-results?keywords=Campinas",
    "Merck": "https://careers.merckgroup.com/global/en/search-results?keywords=Campinas",
    "Basf": "https://basf.jobs/red_SA/search/",
    "Nestle": "https://jobdetails.nestle.com/search/?q=&locationsearch=Campinas",
    "Unilever": "https://careers.unilever.com/search-jobs/Campinas",
    "Synopsys": "https://careers.synopsys.com/search-jobs/Brazil",
    "Pepsico": "https://www.pepsicojobs.com/main/jobs?location=Brazil",
    "Assertiva": "https://assertiva.gupy.io/",
    "Clearsale": "https://clearsale.gupy.io/",
    "Icarotech": "https://icarotech.gupy.io/",
    "Itau": "https://vemproitau.gupy.io/",
    "Eurofarma": "https://eurofarma.gupy.io/",
    "Suzano": "https://suzano.gupy.io/",
    # --- Empresas do PDF, parte 2 (2026-12-09) ---
    "Agibank": "https://job-boards.greenhouse.io/agibank",
    "Ems": "https://gruponc.izirh.io/",
    "Fedex": "https://fedex.wd1.myworkdayjobs.com/FXE-LAC_External_Career_Site",
    "Whitemartins": "https://trabalheconosco.vagas.com.br/white-martins/oportunidades",
    "Raizen": "https://genteraizen.gupy.io/",
    "Ache": "https://vagasache.gupy.io/",
    "Sofist": "https://vemprasofist.gupy.io/",
    "Tetrapak": "https://jobs.tetrapak.com/search/",
    "Nttdata": "https://careers.nttdata.com/global/en/search-results?keywords=Brazil",
    "Cargill": "https://careers.cargill.com/en/search-jobs",
    "Ups": "https://www.jobs-ups.com/ccsa/pt/search-results?location=Brazil",
    "Mercedes": "https://mercedes-benz_cars.gupy.io/",
    "Pirelli": "https://prl-prd-pc.lg.com.br/Vagas/c/1D46EB9C-4170-4223-93B5-6A968E76A7EA/p/trabalheconosco/pt-BR/Busca/Vagas",
    # --- Levantamento de empresas novas (data/levantamento-novas-empresas.md, 2026-12-09) ---
    "Eaton": "https://jobs.eaton.com/",
    "Kyndryl": "https://kyndryl.avature.net/en_US/careersmarketplace/SearchJobs/Hortolandia",
    "Cpqd": "https://cpqd.recruitee.com/",
    "Cnpem": "https://cnpem.gupy.io/",
    "Siemens": "https://jobs.siemens.com/en_US/externaljobs/SearchJobs/Jundiai",
    "Caterpillar": "https://cat.wd5.myworkdayjobs.com/CaterpillarCareers",
    "Matera": "https://matera.inhire.app/vagas",
    "Thomsonreuters": "https://thomsonreuters.wd5.myworkdayjobs.com/External_Career_Site",
    "Pwc": "https://pwc.wd3.myworkdayjobs.com/Global_Experienced_Careers",
    "Ey": "https://careers.ey.com/ey/search/?q=&locationsearch=Campinas",
    "Mahle": "https://careers.mahle.com/?optionsFacetsDD_country=BR&locale=pt_BR",
    "Flex": "https://flextronics.wd1.myworkdayjobs.com/Careers",
    "Sidi": "https://sidi.gupy.io/",
    "Padtec": "https://padtec.gupy.io/",
    "Stefanini": "https://stefanini.gupy.io/",
    "Montreal": "https://montreal.gupy.io/",
    "Topaz": "https://topazbrasil.gupy.io/",
    "Hitss": "https://globalhitss.gupy.io/",
    "Arcor": "https://arcor.gupy.io/",
    "Elgin": "https://sejaelgin.gupy.io/",
    "Stine": "https://stinesementes.gupy.io/",
    "Michelin": "https://michelinconnectedfleet.gupy.io/",
}

# Lista de scrapers ativos
SCRAPERS_ATIVOS = [
    ("Bosch", "Bosch"),
    ("CPFL", "CPFL"),
    ("CI&T", "CI&T"),
    ("JohnDeere", "John Deere"),
    ("Enforce", "Enforce"),
    ("Dell", "Dell"),
    ("Lenovo", "Lenovo"),
    ("Venturus", "Venturus"),
    ("Ype", "Ype"),
    ("Kryptus", "Kryptus"),
    ("Sensedia", "Sensedia"),
    ("Ambevtech", "Ambevtech"),
    ("Kumulus", "Kumulus"),
    ("Ifood", "Ifood"),
    ("Ibm", "IBM"),
    ("Samsung", "Samsung"),
    ("Motorola", "Motorola"),
    ("Eldorado", "Eldorado"),
    ("Huawei", "Huawei"),
    ("Generalmotors", "General Motors"),
    ("Honda", "Honda"),
    ("Toyota", "Toyota"),
    ("Cnhindustrial", "CNH Industrial"),
    ("Goodyear", "Goodyear"),
    ("Tresm", "3M"),
    # --- Empresas do PDF (2026-12-08) ---
    ("Cadence", "Cadence"),
    ("Hp", "HP"),
    ("Broadcom", "Broadcom"),
    ("Santander", "Santander"),
    ("Bayer", "Bayer"),
    ("Serasa", "Serasa Experian"),
    ("Syngenta", "Syngenta"),
    ("Dhl", "DHL"),
    ("Merck", "Merck"),
    ("Basf", "BASF"),
    ("Nestle", "Nestlé"),
    ("Unilever", "Unilever"),
    ("Synopsys", "Synopsys"),
    ("Pepsico", "PepsiCo"),
    ("Assertiva", "Assertiva"),
    ("Clearsale", "ClearSale"),
    ("Icarotech", "Icaro Tech"),
    ("Itau", "Itaú Unibanco"),
    ("Eurofarma", "Eurofarma"),
    ("Suzano", "Suzano"),
    # --- Empresas do PDF, parte 2 (2026-12-09) ---
    ("Agibank", "Agibank"),
    ("Ems", "EMS"),
    ("Fedex", "FedEx"),
    ("Whitemartins", "White Martins"),
    ("Raizen", "Raízen"),
    ("Ache", "Aché"),
    ("Sofist", "Sofist"),
    ("Tetrapak", "Tetra Pak"),
    ("Nttdata", "NTT Data"),
    ("Cargill", "Cargill"),
    ("Ups", "UPS"),
    ("Pirelli", "Pirelli"),
    ("Mercedes", "Mercedes-Benz"),
    # --- Levantamento de empresas novas (2026-12-09) ---
    ("Eaton", "Eaton"),
    ("Kyndryl", "Kyndryl"),
    ("Cpqd", "CPqD"),
    ("Cnpem", "CNPEM"),
    ("Siemens", "Siemens"),
    ("Caterpillar", "Caterpillar"),
    ("Matera", "Matera"),
    ("Thomsonreuters", "Thomson Reuters"),
    ("Pwc", "PwC"),
    ("Ey", "EY"),
    ("Mahle", "Mahle"),
    ("Flex", "Flex"),
    ("Sidi", "SiDi"),
    ("Padtec", "Padtec"),
    ("Stefanini", "Stefanini"),
    ("Montreal", "Montreal"),
    ("Topaz", "Topaz"),
    ("Hitss", "Hitss"),
    ("Arcor", "Arcor"),
    ("Elgin", "Elgin"),
    ("Stine", "Stine Sementes"),
    ("Michelin", "Michelin Connected Fleet"),
]

# Scrapers em que "0 vagas" é o normal (empresa grande não-tech, ou quase sem vaga na RMC):
# não entram no e-mail de alerta de scrapers vazios, senão o alerta vira ruído diário.
# ⚠️ Contrapartida: se um destes quebrar, o alerta não avisa — conferir o log de vez em quando.
# Vazio de propósito. O alerta só dispara quando o SITE voltou 0 vagas (scraper quebrado ou site vazio);
# se havia vagas mas nenhuma passou no filtro de região/tech, não alerta (ver _ats.vagas_brutas).
# Para silenciar uma empresa, adicione a chave dela aqui (ex.: "Cadence").
SCRAPERS_SEM_ALERTA: set[str] = set()

# Valor do campo `empresa` gravado nas vagas, quando difere do nome em SCRAPERS_ATIVOS.
# Usado para limpar as vagas antigas de uma empresa cujo site respondeu mas sem vaga na região/tech.
EMPRESA_NO_BANCO = {"Ambevtech": "Ambev Tech"}

# Configuração da Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "SUA_API_KEY_AQUI")  # Lê do arquivo .env

# Configurações do Supabase
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

# Ambiente: "dev" só manda email pro id=1, "prod" manda pra todos
ENV = os.getenv("ENV", "dev")

# URL pública do GitHub Pages (ex: https://seu-usuario.github.io/019jobs)
GITHUB_PAGES_URL = os.getenv("GITHUB_PAGES_URL", "")
