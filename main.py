import requests
import os
import json
import time
from groq import Groq # Biblioteca oficial do Groq
from dotenv import load_dotenv 
from colorama import Fore, Back, Style, init

load_dotenv()
init(autoreset=True)

# Obtém o diretório do script atual para garantir que os arquivos sejam encontrados
# independentemente de onde o script é executado
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

GROQ_API_KEY = os.getenv('GROQ_API_KEY')
GROQ_MODEL =  os.getenv('GROQ_MODEL')

    
def gerar_descricao_groq(nome_curso):
    client = Groq(api_key=GROQ_API_KEY)
    prompt = f"Crie uma descrição genérica com até 100 palavras para o curso: {nome_curso}."
    
    # Loop infinito para tentar novamente após 24h em caso de limite de tokens
    while True:
        try:
            response = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[
                    {"role": "system", "content": "Você é um redator de vendas especialista em cursos online."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=200,
                temperature=0.7
            )
            # Verifica se a resposta contém o texto esperado
            if not response or not hasattr(response, 'choices') or not response.choices:
                raise Exception(Fore.RED + "Resposta da Groq não contém escolhas válidas.")
            content = response.choices[0].message.content.strip() if hasattr(response.choices[0].message, 'content') else None
            if not content:
                raise Exception(Fore.RED + "Resposta da Groq não contém texto de descrição.")
            return content
        except Exception as e:
            error_str = str(e).lower()
            # Verifica se é erro de limite de tokens/quota
            is_rate_limit = (
                'rate limit' in error_str or 
                '429' in error_str or 
                'quota' in error_str or 
                'limit exceeded' in error_str or
                'too many requests' in error_str or
                (hasattr(e, 'status_code') and e.status_code == 429)
            )
            
            if is_rate_limit:
                # Espera 24 horas (86400 segundos)
                horas_espera = 24
                segundos_espera = horas_espera * 3600
                print(Fore.YELLOW + f"\n Limite de tokens alcançado na API Groq!")
                print(Fore.YELLOW + f"Aguardando {horas_espera} horas antes de tentar novamente...")
                print(Fore.YELLOW + f" Tempo de espera: {segundos_espera} segundos")
                
                # Contador regressivo a cada hora
                for hora in range(horas_espera, 0, -1):
                    print(Fore.CYAN + f"   Restam aproximadamente {hora} horas...")
                    time.sleep(3600)  # Espera 1 hora (3600 segundos)
                
                print(Fore.GREEN + f"Tempo de espera concluído! Tentando novamente...\n")
                continue  # Tenta novamente após 24 horas
            else:
                # Para outros erros, imprime e sai
                print(Fore.RED + f"Erro crítico na IA Groq: {e}")
                exit(1)



def gerar_seo(nome, descricao):
    titulo_seo = f"{nome} | Cursos Online"
    descricao_seo = descricao[:155]  # Limite típico para meta description
    return {
        '_yoast_wpseo_title': titulo_seo,
        '_yoast_wpseo_metadesc': descricao_seo,
        '_yoast_wpseo_focuskw': nome
    }

def criar_produto_woocommerce(nome, descricao, img_id, seo_fields, category_id, products_url, consumer_key, consumer_secret ):
    produto = {
        'name': nome,
        'type': 'simple',
        'regular_price': '35.90',
        'description': descricao,
        'images': [
            {'id': img_id}
        ],
        'categories': [
            {'id': category_id}
        ],
        'meta_data': [
            {'key': k, 'value': v} for k, v in seo_fields.items()
        ]
    }
    response = requests.post(
        products_url,
        auth=(consumer_key, consumer_secret),
        json=produto
    )
    if response.status_code in [200, 201]:
        print(Fore.GREEN + f"Produto '{nome}' criado com sucesso!")
    else:
        print(Fore.RED + f"Erro ao criar '{nome}': {response.text}")

def read_course_list(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        return [line.strip() for line in f if line.strip()]

def read_progress_file():
   try:
      session_path = os.path.join(SCRIPT_DIR, 'session.json')
      with open(session_path, 'r', encoding='utf-8') as f: 
           data_2 = json.load(f)
           return int(data_2['counter'])
   except:
        return 0


def save_progress_file(index):
    session_path = os.path.join(SCRIPT_DIR, 'session.json')
    with open(session_path, 'r', encoding='utf-8') as f: 
           data_2 = json.load(f)
           data_2['counter'] = index
    with open(session_path, 'w', encoding='utf-8') as f: 
         json.dump(data_2, f, indent=4)



def cadastrar_site():  
    name_site = input(Fore.BLUE + "Digite o nome do site:\n")
    products_url = input(Fore.BLUE + "Digite a URL dos produtos:\n")
    consumer_key = input(Fore.BLUE + "Digite a Consumer Key:\n")
    consumer_secret = input(Fore.BLUE + "Digite a Consumer Secret:\n")
    site = {
        "name": name_site,
        "products_url": products_url,
        "consumer_key": consumer_key,
        "consumer_secret": consumer_secret
    }
    sites_path = os.path.join(SCRIPT_DIR, 'sites.json')
    try:
      with open(sites_path, 'r', encoding='utf-8') as f: 
        data = json.load(f)
      print(Fore.GREEN + f"Site {name_site} cadastrado com sucesso!")
    except FileNotFoundError:
        data = []
    data.append(site)
    with open(sites_path, 'w', encoding='utf-8') as f: 
        data = json.dump(data, f, indent=4)


def start_upload():
    name_sites = []
    sites_path = os.path.join(SCRIPT_DIR, 'sites.json')
    try:
     with open(sites_path, 'r', encoding='utf-8') as f: 
        data = json.load(f)
    except FileNotFoundError:
        print(Fore.RED + "Você precisa cadastrar algum site!")
        exit()
    for name_site in data:
        name_sites.append(name_site['name'])
    for index, name_site in enumerate (name_sites):
      print(Fore.YELLOW + f'{index+1}.{name_site}')
    try:
      option = int(input(Fore.RED + "Digite uma opção:\n"))
    except:
        print(Fore.RED + "Indice inválido!")
    
    img_id = input(Fore.BLUE + "Digite  o ID da imagem:\n")
    category_id = input(Fore.BLUE + "Digite o ID da categoria:\n")
    site_filtrado = [item for item in data if item['name'] == name_sites[option-1]]
    
    for item in site_filtrado:
        item['img_id'] = img_id
        item['category_id'] = category_id
        item['counter'] = 0

        session_path = os.path.join(SCRIPT_DIR, 'session.json')
        try:
          with open(session_path, 'r', encoding='utf-8') as f: 
           data_2 = json.load(f)
        except FileNotFoundError:
           data_2 = {}
        data_2.update(item)
        with open(session_path, 'w', encoding='utf-8') as f: 
             data = json.dump(data_2, f, indent=4)
    upload(0)

    
    
  

def upload(progress):
    session_path = os.path.join(SCRIPT_DIR, 'session.json')
    with open(session_path, 'r', encoding='utf-8') as f: 
        data = json.load(f)
    img_id = data['img_id']
    category_id = data['category_id']
    products_url = data['products_url']
    consumer_key =  data['consumer_key']
    consumer_secret = data['consumer_secret']
    courses_list_path = os.path.join(SCRIPT_DIR, 'courses_list.txt')
    courses = read_course_list(courses_list_path)
    i = 0
    for idx, course in enumerate(courses[progress:], start=progress):
        try:
            print(Fore.LIGHTGREEN_EX + f"Processando curso {idx+1}: {course}")
            descricao = gerar_descricao_groq(course)
            seo = gerar_seo(course, descricao)
            criar_produto_woocommerce(course, descricao, img_id, seo, category_id, products_url, consumer_key, consumer_secret)
            save_progress_file(idx + 1)
            i += 1
            if i == 1000:
                print("Limite diário atingido!")
                break
        except Exception as e:
            print(Fore.RED + f"Erro ao criar curso '{course}': {e}")
            break
    else:
        # Só executa se o loop terminar sem break
        print(Fore.GREEN + "Cursos subidos com sucesso!")
        session_path = os.path.join(SCRIPT_DIR, 'session.json')
        with open(session_path, 'w') as f:
            json.dump({}, f, indent=4)




def menu():
    print(Fore.BLUE + "1. Cadastrar Site")
    print(Fore.BLUE + "2. Iniciar Upload de cursos")
    print(Fore.BLUE + "3. Sair")
    return input(Fore.RED + "Escolha uma opção: ")

def loop_menu ():
    while True:
        option = menu()
        if option == "1":
            cadastrar_site()
        elif option == "2":
            start_upload()
            
        elif option == "3":
            break
        else:
            print(Fore.RED + "Opção inválida!")





if __name__ == '__main__':
    progress = read_progress_file()
    if progress > 0:
        resp = input("Quer continuar de onde parou? [S/N]")
        if resp.lower() == "s" or resp.lower() == "sim" :
            upload(progress)
        elif resp.lower() == "n" or resp.lower() == "não" or resp.lower() == "nao":
            session_path = os.path.join(SCRIPT_DIR, 'session.json')
            with open(session_path, 'w') as f:
               json.dump({}, f, indent=4)
            loop_menu()
        else:
            print(Fore.RED + "Digite sim ou não!!!")
    else: 
        session_path = os.path.join(SCRIPT_DIR, 'session.json')
        with open(session_path, 'w') as f:
               json.dump({}, f, indent=4)
        loop_menu()  


