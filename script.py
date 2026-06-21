import argparse
import requests
from requests.exceptions import RequestException, Timeout
import json
import csv
import os
from datetime import datetime 
def save_to_csv(data, file_path):
    """Дописывает собранные данные в CSV-файл с автоматическим созданием шапки."""
    try:
        # Проверяем, существует ли файл, чтобы понять, нужна ли шапка таблицы
        file_exists = os.path.isfile(file_path)
        headers = list(data.keys())
        
        with open(file_path, 'a', encoding='utf-8', newline='') as f:
            # Указываем delimiter=';' (точка с запятой), чтобы Excel сразу открывал файл корректно
            writer = csv.DictWriter(f, fieldnames=headers, delimiter=';')
            
            if not file_exists:
                writer.writeheader()
                
            writer.writerow(data)
            print(f"  [ДАННЫЕ ЗАПИСАНЫ]: Результат успешно добавлен в файл '{file_path}'")
            
    except Exception as e:
        print(f"\n[ОШИБКА ЗАПИСИ В CSV]: {e}")

def check_urls(urls, timeout_value, log_file):
    """Функция проверки списков URL."""
    if not urls:
        print("\n[СТОП]: Список URL пуст. Нечего проверять.")
        return

    print(f"\n--- НАЧАЛО ПРОВЕРКИ ---")
    print(f"Всего ссылок на проверку: {len(urls)}")
    print(f"Результаты будут сохранены в: {os.path.abspath(log_file)}")

    for url in urls:
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        print(f"\nПроверяем: {url}")
        
        result_data = {
            "url": url,
            "status": "success",
            "status_code": None,
            "elapsed_seconds": None,
            "error_message": None,
            "Timestamp": None,
        }
        result_data["Timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            response = requests.head(url, timeout=timeout_value)
            
            if response.status_code == 403 or response.status_code == 405:
                print(f"  [HEAD недоступен, код {response.status_code}]. Пробуем GET...")
                response = requests.get(url, timeout=timeout_value)
                
            print(f"  Статус-код: {response.status_code}")
            print(f"  Время ответа: {response.elapsed.total_seconds()} сек.")
            
            result_data["status_code"] = response.status_code
            result_data["elapsed_seconds"] = response.elapsed.total_seconds()
            
        except Timeout:
            error_text = f"Превышен таймаут ожидания ({timeout_value} сек.)"
            print(f"  Ошибка: {error_text}")
            result_data["status"] = "timeout"
            result_data["error_message"] = error_text
            
        except RequestException as e:
            error_text = str(e)
            print(f"  Ошибка запроса: {error_text}")
            result_data["status"] = "error"
            result_data["error_message"] = error_text

        # Сохранение
        save_to_csv(result_data, log_file)
        
    print(f"\n--- ПРОВЕРКА ЗАВЕРШЕНА ---")

def main():
    parser = argparse.ArgumentParser(description="Скрипт для проверки доступности сайтов.")
    parser.add_argument('urls', nargs='*', help='Список URL через пробел')
    parser.add_argument('-f', '--file', default='links.txt', help='Путь к файлу со ссылками')
    parser.add_argument('--timeout', type=int, default=5, help='Максимальное время ожидания')
    parser.add_argument('--log', default='results.csv', help='Путь к CSV-файлу лога')

    args = parser.parse_args()
    if os.path.exists(args.log):
        os.remove(args.log)
        print(f"[ИНФО]: Старый файл {args.log} успешно очищен для новой записи.")
    # Сбор URL-адресов
    if args.urls:
        print(f"[ИНФО]: Получены URL из командной строки.")
        urls_to_check = args.urls
    else:
        print(f"[ИНФО]: Попытка чтения ссылок из файла: {args.file}")
        try:
            with open(args.file, 'r', encoding='utf-8') as file:
                urls_to_check = [line.strip() for line in file if line.strip()]
            print(f"[ИНФО]: Из файла успешно прочитано ссылок: {len(urls_to_check)}")
        except FileNotFoundError:
            print(f"[ОШИБКА]: Файл '{args.file}' не найден, и аргументы командной строки не переданы.")
            return

    check_urls(urls_to_check, args.timeout, args.log)

if __name__ == '__main__':
    main()