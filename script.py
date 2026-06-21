import argparse
import requests
from requests.exceptions import RequestException, Timeout
import json
import csv
import os
from datetime import datetime 

import time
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

        # 1. СНАЧАЛА создаем переменную (с маленькой буквы)
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 2. ЗАТЕМ используем её в словаре
        result_data = {
            "Timestamp": timestamp,     # Теперь ошибки не будет!
            "URL": url,                 
            "Status": "DOWN",           
            "HTTP_Code": "N/A",         
            "Response_Time_ms": "N/A",  
            "Error_Message": None
        }
        result_data["Timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            # Отправка гибридного HEAD-запроса
            response = requests.head(url, timeout=timeout_value)
            
            # Перестраховка через GET при блокировках HEAD
            if response.status_code == 403 or response.status_code == 405:
                response = requests.get(url, timeout=timeout_value)
                
            # iii. Считаем время отклика в миллисекундах и округляем до 2 знаков
            response_time_ms = round(response.elapsed.total_seconds() * 1000, 2)
            
            # iv. Определяем статус UP (если код 2xx, т.е. от 200 до 299)
            if 200 <= response.status_code < 300:
                status_str = "UP"
            else:
                status_str = "DOWN"
                
            # Заполняем собранные данные
            result_data["Status"] = status_str
            result_data["HTTP_Code"] = response.status_code
            result_data["Response_Time_ms"] = response_time_ms
            
            # Вывод лога в консоль (а)
            print(f"[{timestamp}] URL: {url} | Status: {status_str} | Code: {response.status_code} | Time: {response_time_ms} ms")
            
        except Timeout:
            error_text = f"Timeout ({timeout_value}s)"
            result_data["Error_Message"] = error_text
            print(f"[{timestamp}] URL: {url} | Status: DOWN | Error: {error_text}")
            
        except RequestException as e:
            error_text = type(e).__name__  # Короткое имя сетевой ошибки
            result_data["Error_Message"] = error_text
            print(f"[{timestamp}] URL: {url} | Status: DOWN | Error: {error_text}")

        # Запись лога в CSV-файл (а)
        save_to_csv(result_data, log_file)
        
    print(f"\n--- ПРОВЕРКА ЗАВЕРШЕНА ---")

def main():
    parser = argparse.ArgumentParser(description="Скрипт для проверки доступности сайтов.")
    parser.add_argument('urls', nargs='*', help='Список URL через пробел')
    parser.add_argument('-f', '--file', default='links.txt', help='Путь к файлу со ссылками')
    parser.add_argument('--timeout', type=int, default=5, help='Максимальное время ожидания')
    parser.add_argument('--log', default='results.csv', help='Путь к CSV-файлу лога')
    parser.add_argument('--interval', type=int, default=1, help='...')
    args = parser.parse_args()
    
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
    if os.path.exists(args.log):
        os.remove(args.log)
        print(f"[ИНФО]: Старый файл {args.log} успешно очищен для новой записи.")
    try:
       
        while True:
            check_urls(urls_to_check, args.timeout, args.log)
            print(f"Ожидание {args.interval} мин. до следующей проверки...")
            time.sleep(args.interval * 60)  # Переводим минуты в секунды [1]
    except KeyboardInterrupt:
        print("\n[ИНФО]: Скрипт остановлен пользователем.")
    
if __name__ == '__main__':
    main()