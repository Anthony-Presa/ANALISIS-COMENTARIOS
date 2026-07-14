"""
analyzer.py
===========
Módulo de análisis NLP para comentarios de egresados.
Incluye:
  - Limpieza y normalización de texto
  - Clasificación por temas (reglas + TF-IDF)
  - Análisis de sentimiento (léxico español)
"""

import re
import unicodedata
import string
from typing import List, Tuple, Dict, Optional
import pandas as pd


# ─────────────────────────────────────────
#  DICCIONARIO DE TEMAS
#  Cada tema tiene palabras clave ponderadas.
#  Se puede extender fácilmente.
# ─────────────────────────────────────────
TOPIC_KEYWORDS: Dict[str, List[str]] = {
    "Calidad Académica": [
        "maestro", "maestra", "profesor", "profesora", "docente", "catedratico",
        "clase", "clases", "materia", "materias", "asignatura", "ensenanza",
        "ensenanza", "aprendizaje", "conocimiento", "contenido", "curriculo",
        "programa", "plan de estudios", "licenciatura", "posgrado", "maestria",
        "calidad academica", "nivel academico", "preparacion", "formacion",
        "educacion", "academico", "academica", "investigacion", "tesis",
        "titulacion", "titulacion", "examen", "evaluacion", "metodologia",
        "didactica", "pedagogia",
    ],
    "Infraestructura": [
        "instalacion", "instalaciones", "aula", "aulas", "salon", "salones",
        "laboratorio", "laboratorios", "talleres", "taller",
        "biblioteca", "cafeteria", "cafeteria", "estacionamiento",
        "bano", "sanitario", "sanitarios", "servicio", "servicios sanitarios",
        "edificio", "campus", "infraestructura", "equipamiento", "equipo", "equipos",
        "computadora", "computadoras", "internet", "wifi", "red",
        "tecnologia", "mantenimiento", "limpieza", "aseo",
        "espacio", "espacios", "silla", "sillas", "mesa", "mesas",
        "proyector", "pantalla", "iluminacion", "luz", "ventilacion", "aire acondicionado",
        "acceso", "rampas", "elevador", "accesibilidad",
        "mobiliario", "mobiliario escolar", "instalaciones fisicas",
    ],
    "Bolsa de Trabajo / Empleo": [
        "empleo", "trabajo", "bolsa de trabajo", "oferta laboral", "vacante",
        "empresa", "empresas", "vinculacion", "bolsa laboral", "contratacion",
        "sector laboral", "mercado laboral", "campo laboral", "oportunidad laboral",
        "insertion", "insercion laboral", "practicas", "pasantia", "pasantias",
        "internado", "practicas profesionales", "servicio social",
    ],
    "Trámites Administrativos": [
        "tramite", "tramites", "administrativo", "administrativos", "papeleria",
        "documento", "documentacion", "certificado", "certificacion",
        "constancia", "carta", "credencial", "titulo", "cedula", "ventanilla",
        "oficina", "departamento", "secretaria", "burocracia", "proceso",
        "procedimiento", "requisito", "requisitos", "tiempo", "demora",
        "lento", "rapido", "eficiente", "ineficiente", "atencion",
    ],
    "Atención al Estudiante / Egresado": [
        "atencion", "servicio", "trato", "amable", "amabilidad", "cordial",
        "respuesta", "informacion", "orientacion", "apoyo", "ayuda", "soporte",
        "comunicacion", "egresado", "alumni", "exalumno", "contacto",
        "seguimiento", "tutoria", "tutor", "asesor", "asesoría",
        "asesoramiento", "vinculacion egresado",
    ],
    "Costos / Finanzas": [
        "costo", "costos", "precio", "precios", "caro", "costoso", "barato",
        "economico", "pago", "pagos", "cuota", "mensualidad", "beca", "becas",
        "descuento", "financiamiento", "credito educativo", "colegiatura",
        "inscripcion", "aranceles", "dinero", "inversion",
    ],
    "Actividades Extracurriculares": [
        "deporte", "deportes", "actividad", "actividades", "cultura", "cultural",
        "arte", "musica", "teatro", "extracurricular", "club", "sociedad",
        "asociacion", "congreso", "evento", "taller", "conferencia", "seminario",
        "diplomado", "foro", "concurso", "olimpiada",
    ],
    "Tecnología y Plataformas Digitales": [
        "plataforma", "sistema", "portal", "pagina web", "sitio web", "app",
        "aplicacion", "digital", "virtual", "en linea", "online", "blackboard",
        "moodle", "classroom", "zoom", "teams", "correo", "email",
        "acceso digital", "herramienta digital", "software", "tecnologico",
    ],
    "Valores / Ambiente Universitario": [
        "ambiente", "valores", "comunidad", "compañerismo", "respeto",
        "inclusioon", "inclusion", "diversidad", "etica", "responsabilidad",
        "convivencia", "relacion", "social", "amistad", "experiencia",
        "vida universitaria", "cultura universitaria",
    ],
    "Oferta Académica / Carreras": [
        "carrera", "carreras", "oferta", "oferta educativa", "modalidad",
        "semipresencial", "presencial", "online", "virtual", "a distancia",
        "hibrido", "flex", "especializacion", "posgrado", "diplomado",
        "certificacion", "nuevo programa",
    ],
    "Recomendación General": [
        "recomendaria", "recomiendo", "recomendable", "sugiero", "sugiero que",
        "excelente universidad", "buena universidad", "orgulloso",
        "encuesta", "cuestionario", "opinion", "sugerencia", "comentario general",
        "me parece", "considero", "creo que",
    ],
    "Satisfacción General": [
        "satisfecho", "satisfecha", "satisfaccion", "contento", "contenta",
        "feliz", "agradecido", "agradecida", "gracias", "bien", "muy bien",
        "excelente", "bueno", "buena", "muy bueno", "conforme", "de acuerdo",
        "positivo", "favorable",
    ],
}

# ─────────────────────────────────────────
#  LÉXICO DE SENTIMIENTO EN ESPAÑOL
# ─────────────────────────────────────────
POSITIVE_WORDS = {
    # Adjetivos positivos
    "excelente", "bueno", "buena", "buenos", "buenas", "magnifico", "magnifico",
    "magnificca", "magnificas", "maravilloso", "maravillosa", "increible",
    "fantastico", "fantastica", "genial", "estupendo", "estupenda", "perfecto",
    "perfecta", "optimo", "optima", "sobresaliente", "destacado", "destacada",
    "eficiente", "eficaz", "efectivo", "efectiva", "excelso", "notable",
    "satisfactorio", "satisfactoria", "positivo", "positiva", "favorable",
    "conveniente", "adecuado", "adecuada", "apropiado", "apropiada",
    # Verbos y expresiones
    "felicitar", "agradecer", "gracias", "recomiendo", "recomendaria",
    "satisfecho", "satisfecha", "conforme", "orgulloso", "orgullosa",
    "mejorado", "mejorar", "superado", "logrado", "cumplido",
    # Adverbios
    "bien", "muy bien", "bastante bien", "correctamente",
    "eficientemente",
    # Emociones
    "contento", "contenta", "feliz", "alegre", "emocionado",
    "motivado", "motivada", "ilusionado", "ilusionada",
}

NEGATIVE_WORDS = {
    # Adjetivos negativos
    "malo", "mala", "malos", "malas", "terrible", "horrible", "pesimo",
    "pesima", "deficiente", "deficientes", "inadecuado", "inadecuada",
    "insuficiente", "insuficientes", "pobre", "escaso", "escasa",
    "decepcionante", "frustrante", "molesto", "molesta", "ineficiente",
    "ineficaz", "lento", "lenta", "tardado", "tardada",
    # Verbos negativos
    "fallar", "falto", "falta", "faltan", "carece", "carecen",
    "necesita", "necesitan", "mejorar", "corregir", "cambiar",
    "quejarse", "queja", "quejas", "problema", "problemas",
    "dificultad", "dificultades", "inconveniente", "inconvenientes",
    # Emociones negativas
    "insatisfecho", "insatisfecha", "decepcionado", "decepcionada",
    "frustrado", "frustrada", "enojado", "enojada", "molesto", "molesta",
    "preocupado", "preocupada", "triste",
    # Negaciones
    "no", "nunca", "jamas", "tampoco", "ninguno", "ninguna",
    # Críticas directas
    "abandono", "descuido", "negligencia", "corrupcion", "discriminacion",
    "injusto", "injusta", "inequitativo", "inequitativa",
}

NEGATION_WORDS = {"no", "nunca", "jamas", "tampoco", "sin", "ni"}
INTENSIFIERS = {"muy", "sumamente", "extremadamente", "bastante", "demasiado", "poco", "algo"}


# ─────────────────────────────────────────
#  CORRECCIONES COMUNES
# ─────────────────────────────────────────
COMMON_CORRECTIONS = {
    r"\bq\b": "que",
    r"\btb\b": "también",
    r"\btbm\b": "también",
    r"\bxq\b": "porque",
    r"\bpq\b": "porque",
    r"\bxfa\b": "por favor",
    r"\bxfavor\b": "por favor",
    r"\bd\b": "de",
    r"\bkiero\b": "quiero",
    r"\bkieres\b": "quieres",
    r"\bk\b": "que",
    r"\bsii\b": "sí",
    r"\bok\b": "bien",
    r"\bokkk+\b": "bien",
    r"\bmas\b": "más",
    r"\bgracias\b": "gracias",
}


class CommentAnalyzer:
    """Analizador principal de comentarios de egresados."""

    def __init__(self, min_words: int = 3):
        self.min_words = min_words

    # ──────────────────────────────
    #  LIMPIEZA DE TEXTO
    # ──────────────────────────────
    def _normalize_unicode(self, text: str) -> str:
        """Corrige problemas de encoding y normaliza caracteres Unicode."""
        # Intentar corregir encoding mojibake (latin-1 mal interpretado como utf-8)
        try:
            text = text.encode("latin-1").decode("utf-8")
        except (UnicodeDecodeError, UnicodeEncodeError):
            pass

        # Normalizar a NFC
        text = unicodedata.normalize("NFC", text)
        return text

    def _fix_accents(self, text: str) -> str:
        """Restaura tildes comunes perdidas."""
        # Reemplazos para vocales con tilde frecuentes
        fixes = {
            r"\bmas\b": "más",
            r"\btambien\b": "también",
            r"\basí\b": "así",
            r"\basi\b": "así",
            r"\baun\b": "aún",
        }
        for pattern, replacement in fixes.items():
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
        return text

    def clean_text(self, text: str) -> Optional[str]:
        """
        Limpia y normaliza un comentario individual.
        Devuelve None si el texto no tiene suficiente contenido.
        """
        if not text or not isinstance(text, str):
            return None

        # 1. Eliminar placeholders vacíos
        stripped = text.strip()
        if stripped in ("-", "--", "---", ".", "..", "n/a", "na", "ninguno", "ninguna", "nada"):
            return None

        # 2. Normalizar unicode
        text = self._normalize_unicode(stripped)

        # 3. Aplicar correcciones de abreviaciones informales
        for pattern, replacement in COMMON_CORRECTIONS.items():
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

        # 4. Eliminar emojis y caracteres especiales no relevantes
        text = re.sub(r"[^\w\sáéíóúüñÁÉÍÓÚÜÑ.,;:!?¿¡()\-]", " ", text)

        # 5. Eliminar URLs
        text = re.sub(r"https?://\S+|www\.\S+", "", text)

        # 6. Colapsar espacios múltiples
        text = re.sub(r"\s{2,}", " ", text).strip()

        # 7. Capitalizar primera letra (sin tocar mayúsculas del resto)
        if text:
            text = text[0].upper() + text[1:]

        # 8. Verificar longitud mínima
        words = [w for w in text.split() if len(w) > 1]
        if len(words) < self.min_words:
            return None

        return text

    def _to_searchable(self, text: str) -> str:
        """Convierte texto a forma normalizada sin tildes para búsqueda."""
        text = text.lower()
        # Eliminar tildes para comparación
        nfkd = unicodedata.normalize("NFKD", text)
        ascii_text = "".join(c for c in nfkd if not unicodedata.combining(c))
        return ascii_text

    # ──────────────────────────────
    #  CLASIFICACIÓN POR TEMAS
    # ──────────────────────────────
    def classify_topics(self, text: str) -> List[str]:
        """
        Clasifica un comentario en uno o más temas.
        Usa coincidencia de palabras clave con normalización.
        """
        if not text:
            return ["Sin clasificar"]

        searchable = self._to_searchable(text)
        matched_topics = []
        scores: Dict[str, int] = {}

        for topic, keywords in TOPIC_KEYWORDS.items():
            score = 0
            for kw in keywords:
                kw_norm = self._to_searchable(kw)
                # Coincidencia de frase completa (con límites de palabra)
                pattern = r"\b" + re.escape(kw_norm) + r"\b"
                matches = len(re.findall(pattern, searchable))
                if matches > 0:
                    # Frases más largas tienen más peso
                    word_count = len(kw_norm.split())
                    score += matches * word_count
            if score > 0:
                scores[topic] = score

        if not scores:
            return ["Sin clasificar"]

        # Devolver los temas con al menos 1 punto, ordenados por score
        sorted_topics = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        # Limitar a máximo 3 temas por comentario para no sobrecargar
        result = [t for t, s in sorted_topics[:3]]
        return result

    def classify_topics_batch(self, texts: List[str]) -> List[List[str]]:
        """Clasifica una lista de comentarios."""
        return [self.classify_topics(t) for t in texts]

    # ──────────────────────────────
    #  ANÁLISIS DE SENTIMIENTO
    # ──────────────────────────────
    def analyze_sentiment(self, text: str) -> Tuple[str, float]:
        """
        Analiza el sentimiento de un comentario.
        Devuelve (etiqueta, score) donde score ∈ [-1, 1].
        Usa análisis léxico con manejo de negaciones e intensificadores.
        """
        if not text:
            return "Neutral", 0.0

        searchable = self._to_searchable(text)
        tokens = re.findall(r"\b\w+\b", searchable)

        pos_score = 0.0
        neg_score = 0.0
        i = 0

        while i < len(tokens):
            token = tokens[i]
            # Contexto: mirar 2 palabras antes para negaciones
            prev_tokens = tokens[max(0, i-2):i]
            has_negation = any(n in prev_tokens for n in NEGATION_WORDS)

            # Intensificador en contexto previo
            intensity = 1.0
            for p in prev_tokens:
                if p in INTENSIFIERS:
                    intensity = 1.5 if p not in {"poco", "algo"} else 0.5

            if token in POSITIVE_WORDS:
                if has_negation:
                    neg_score += 1.0 * intensity
                else:
                    pos_score += 1.0 * intensity
            elif token in NEGATIVE_WORDS:
                if has_negation:
                    pos_score += 0.5 * intensity  # doble negación atenúa
                else:
                    neg_score += 1.0 * intensity

            i += 1

        # Calcular score neto normalizado
        total = pos_score + neg_score
        if total == 0:
            return "Neutral", 0.0

        net = (pos_score - neg_score) / total

        if net > 0.15:
            label = "Positivo"
        elif net < -0.15:
            label = "Negativo"
        else:
            label = "Neutral"

        return label, round(net, 3)

    def analyze_sentiment_batch(self, texts: List[str]) -> List[Tuple[str, float]]:
        """Analiza sentimiento de una lista de comentarios."""
        return [self.analyze_sentiment(t) for t in texts]

    # ──────────────────────────────
    #  PIPELINE COMPLETO
    # ──────────────────────────────
    def clean_dataframe(
        self,
        df: pd.DataFrame,
        comment_col: str,
        date_col: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Limpia el DataFrame y devuelve uno nuevo con:
        - comentario_original
        - comentario_limpio
        - fecha (si aplica)
        - todas las demas columnas del df original
        """
        records = []
        other_cols = [c for c in df.columns if c not in (comment_col, date_col)]
        
        for _, row in df.iterrows():
            original = str(row[comment_col]) if pd.notna(row[comment_col]) else ""
            cleaned = self.clean_text(original)
            if cleaned is None:
                continue

            record = {
                "comentario_original": original.strip(),
                "comentario_limpio": cleaned,
            }
            if date_col and date_col in df.columns:
                record["fecha"] = row[date_col]
            
            for col in other_cols:
                record[col] = row[col]

            records.append(record)

        result = pd.DataFrame(records)
        return result
