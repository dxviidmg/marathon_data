import requests
from tqdm import tqdm
import pandas as pd
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed


url = "https://resultados.marcate.events/eventos/loadResultado"

#24
#carrera_id = 'SPTMCAR1708028995'
#año = '2024'
#25
carrera_id = 'SPTMCAR1738126024'
año = '2025'

def get_data(carrera_id, numero):
    def safe_number(value):
        try:
            f = float(value)
            return int(f) if f.is_integer() else f
        except (TypeError, ValueError):
            return "NA"

    payload = {"numero": numero, "carreraId": str(carrera_id)}
    response = requests.post(url, data=payload)
    data = response.json()

    # Si no se encuentra el número
    if data.get("encontrado") == "no":
        valor = 'No encontrado'
        return {
            "Numero": numero,
            "Distancia": valor,
            "Nombre": valor,
            "Sexo": valor,
            "Categoria": valor,
            "Lugar general": valor,
            "Tiempo chip": valor,
            "Porcentaje recorrido": valor,
            "Primer intermedio registrado": valor,
            "Ultimo intermedio registrado": valor,
            "Nota": valor
        }

    info = data.get("info", {})
    intermedios = info.get("Intermedios")

    mapping = {
        "Distancia": "distancia",
        "Nombre": "nombre",
        "Sexo": "rama",
        "Categoria": "categoria",
        "Lugar general": "posicion",
        "Tiempo chip": "tiempoChip",
        "Velocidad promedio": "pace",
    }

    result = {"Numero": numero}

    for key, field in mapping.items():
        value = info.get(field)
        if any(x in key for x in ("Lugar", "Participantes", "Velocidad")):
            value = safe_number(value)
        result[key] = value

    # Porcentaje recorrido
    result["Porcentaje recorrido"] = 100
    result["Primer intermedio registrado"] = 5
    result["Ultimo intermedio registrado"] = 40
    result["Nota"] = 'Concluido'

    if safe_number(result.get("Lugar general")) <= 0:
        if intermedios:
            primer_intermedio = int(intermedios[0]["nombre"].replace("K", ""))
            ultimo_intermedio = int(intermedios[-1]["nombre"].replace("K", ""))

            result["Porcentaje recorrido"] = int(ultimo_intermedio / 42 * 100)
            result["Primer intermedio registrado"] = primer_intermedio
            result["Ultimo intermedio registrado"] = ultimo_intermedio

            if primer_intermedio == 5:
                result["Nota"] = 'No concluido'
            else:
                result["Nota"] = 'Trampa detectada'
        else:
            result["Porcentaje recorrido"] = 0
            result["Nota"] = 'Descalificado'
    return result

def run():
    start = 1
    end = 30000
    max_workers = 50  # Número de threads simultáneos

    results = []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Lanzamos todas las requests
        futures = {executor.submit(get_data, carrera_id, i): i for i in range(start, end)}

        # Iteramos conforme se completan
        for future in tqdm(as_completed(futures), total=end-start):
            try:
                results.append(future.result())
            except Exception as e:
                print("Error con número", futures[future], e)

    # Guardamos todo al final
    df = pd.DataFrame(results)
    df = df.sort_values(by="Numero").reset_index(drop=True)
    df.to_excel(f"{carrera_id}-{año}.xlsx", index=False)

run()
