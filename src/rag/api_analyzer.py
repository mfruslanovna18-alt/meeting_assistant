"""
Специализированный модуль для анализа API документации
"""

import re
import json
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)

class APIAnalyzer:
    """
    Анализатор API документации
    """
    
    def __init__(self, retriever):
        self.retriever = retriever
    
    def find_api_document(self, api_name: str) -> Optional[Dict[str, Any]]:
        """
        Находит полный документ API по имени
        """
        # Ищем все чанки, относящиеся к этому API
        results = self.retriever.retrieve_structured(
            api_name,
            n_results=20,  # Запрашиваем больше чанков
            doc_type="api"
        )
        
        if not results:
            return None
        
        # Собираем все чанки в один документ
        full_text = ""
        sources = set()
        
        for result in results:
            full_text += result['text'] + "\n"
            sources.add(result['metadata'].get('filename', 'Unknown'))
        
        # Пытаемся распарсить как JSON
        try:
            # Ищем JSON объект в тексте
            json_match = re.search(r'({.*})', full_text, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
                api_json = json.loads(json_str)
                return {
                    "success": True,
                    "type": "json",
                    "data": api_json,
                    "sources": list(sources),
                    "full_text": full_text
                }
        except:
            pass
        
        # Если не удалось распарсить JSON, возвращаем текст
        return {
            "success": True,
            "type": "text",
            "data": full_text,
            "sources": list(sources),
            "full_text": full_text
        }
    
    def extract_status_codes(self, api_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Извлекает все статус коды из API документации
        """
        status_codes = []
        
        if api_data.get("type") == "json":
            # Работаем с JSON структурой
            data = api_data["data"]
            
            # Рекурсивно ищем все status codes в responses
            def extract_from_obj(obj, path=""):
                if isinstance(obj, dict):
                    # Проверяем, не является ли текущий объект responses
                    for key, value in obj.items():
                        if key == "responses" and isinstance(value, dict):
                            for code, response in value.items():
                                if code.isdigit():
                                    description = ""
                                    if isinstance(response, dict):
                                        description = response.get("description", "")
                                    status_codes.append({
                                        "code": code,
                                        "description": description,
                                        "path": path,
                                        "method": path.split()[-1] if path else ""
                                    })
                        else:
                            # Рекурсивно обходим вложенные объекты
                            new_path = f"{path}.{key}" if path else key
                            extract_from_obj(value, new_path)
                elif isinstance(obj, list):
                    for i, item in enumerate(obj):
                        extract_from_obj(item, f"{path}[{i}]")
            
            extract_from_obj(data)
        
        else:
            # Работаем с текстом - ищем паттерны статус кодов
            text = api_data["data"]
            
            # Ищем блоки responses
            responses_pattern = r'"responses"\s*:\s*{([^}]+)}'
            responses_matches = re.findall(responses_pattern, text, re.DOTALL)
            
            for resp_block in responses_matches:
                # Ищем коды в блоке responses
                code_pattern = r'"(\d{3})"\s*:\s*{([^}]+)}'
                code_matches = re.findall(code_pattern, resp_block, re.DOTALL)
                
                for code, desc_block in code_matches:
                    # Ищем описание
                    desc_match = re.search(r'"description"\s*:\s*"([^"]+)"', desc_block)
                    description = desc_match.group(1) if desc_match else ""
                    
                    status_codes.append({
                        "code": code,
                        "description": description,
                        "path": "",
                        "method": ""
                    })
        
        # Удаляем дубликаты
        unique_codes = {}
        for code in status_codes:
            if code["code"] not in unique_codes:
                unique_codes[code["code"]] = code
        
        return list(unique_codes.values())
    
    def extract_endpoints(self, api_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Извлекает все эндпоинты из API документации
        """
        endpoints = []
        
        if api_data.get("type") == "json":
            data = api_data["data"]
            
            if "paths" in data and isinstance(data["paths"], dict):
                for path, methods in data["paths"].items():
                    if isinstance(methods, dict):
                        for method, details in methods.items():
                            if method.lower() in ['get', 'post', 'put', 'delete', 'patch']:
                                description = ""
                                if isinstance(details, dict):
                                    description = details.get("summary", details.get("description", ""))
                                
                                endpoints.append({
                                    "path": path,
                                    "method": method.upper(),
                                    "description": description
                                })
        
        return endpoints
    
    def extract_schemas(self, api_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Извлекает схемы данных из API документации
        """
        schemas = []
        
        if api_data.get("type") == "json":
            data = api_data["data"]
            
            if "components" in data and "schemas" in data["components"]:
                for schema_name, schema in data["components"]["schemas"].items():
                    schemas.append({
                        "name": schema_name,
                        "type": "object",
                        "properties": list(schema.get("properties", {}).keys()) if isinstance(schema, dict) else []
                    })
        
        return schemas
    
    def analyze_api(self, api_name: str) -> Dict[str, Any]:
        """
        Комплексный анализ API
        """
        # Находим документ
        api_doc = self.find_api_document(api_name)
        
        if not api_doc:
            return {
                "success": False,
                "error": f"API {api_name} не найден"
            }
        
        # Извлекаем информацию
        status_codes = self.extract_status_codes(api_doc)
        endpoints = self.extract_endpoints(api_doc)
        schemas = self.extract_schemas(api_doc)
        
        # Группируем статус коды
        success_codes = [c for c in status_codes if c["code"].startswith('2')]
        client_error_codes = [c for c in status_codes if c["code"].startswith('4')]
        server_error_codes = [c for c in status_codes if c["code"].startswith('5')]
        other_codes = [c for c in status_codes if not c["code"][0] in ['2', '4', '5']]
        
        return {
            "success": True,
            "api_name": api_name,
            "sources": api_doc["sources"],
            "status_codes": {
                "all": status_codes,
                "success": success_codes,
                "client_errors": client_error_codes,
                "server_errors": server_error_codes,
                "other": other_codes,
                "count": len(status_codes)
            },
            "endpoints": {
                "all": endpoints,
                "count": len(endpoints),
                "by_method": {
                    "GET": len([e for e in endpoints if e["method"] == "GET"]),
                    "POST": len([e for e in endpoints if e["method"] == "POST"]),
                    "PUT": len([e for e in endpoints if e["method"] == "PUT"]),
                    "DELETE": len([e for e in endpoints if e["method"] == "DELETE"]),
                    "PATCH": len([e for e in endpoints if e["method"] == "PATCH"])
                }
            },
            "schemas": {
                "all": schemas,
                "count": len(schemas)
            }
        }
    
    def get_status_codes_summary(self, api_name: str) -> str:
        """
        Возвращает текстовое резюме по статус кодам
        """
        analysis = self.analyze_api(api_name)
        
        if not analysis["success"]:
            return analysis["error"]
        
        status = analysis["status_codes"]
        
        result = f"Анализ статус кодов для {api_name}:\n\n"
        
        if status["success"]:
            result += "✅ Успешные ответы:\n"
            for code in status["success"]:
                desc = f" - {code['description']}" if code['description'] else ""
                result += f"  • {code['code']}{desc}\n"
        
        if status["client_errors"]:
            result += "\n❌ Ошибки клиента:\n"
            for code in status["client_errors"]:
                desc = f" - {code['description']}" if code['description'] else ""
                result += f"  • {code['code']}{desc}\n"
        
        if status["server_errors"]:
            result += "\n⚠️ Ошибки сервера:\n"
            for code in status["server_errors"]:
                desc = f" - {code['description']}" if code['description'] else ""
                result += f"  • {code['code']}{desc}\n"
        
        result += f"\n📊 Всего найдено статус кодов: {status['count']}"
        
        return result