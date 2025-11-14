import os
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError 
from dotenv import load_dotenv

# Cargar las variables de entorno (para uso local)
load_dotenv()

# Crear instancia de la aplicación Flask
app = Flask(__name__)

# Configuración de la base de datos PostgreSQL
# IMPORTANTE: Usamos os.getenv('DATABASE_URL') para Render.
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Modelo de la base de datos para Pokémon
class Pokemon(db.Model):
    __tablename__ = 'pokemones'
    
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    tipo = db.Column(db.String(50), nullable=False)
    nivel = db.Column(db.Integer, nullable=False)
    fecha_captura = db.Column(db.String(50), nullable=False)
    evolucion = db.Column(db.String(100))
    descripcion = db.Column(db.Text)
    
@app.route('/', methods=['GET'])
def get_all_pokemones_json():
    """
    Ruta principal. Devuelve todos los pokémones en formato JSON.
    Esta ruta reemplaza la visualización HTML.
    """
    try:
        pokemones = Pokemon.query.all()
        lista_pokemones = []
        for pokemon in pokemones:
            lista_pokemones.append({
                'id': pokemon.id,
                'nombre': pokemon.nombre,
                'tipo': pokemon.tipo,
                'nivel': pokemon.nivel,
                'fecha_captura': pokemon.fecha_captura,
                'evolucion': pokemon.evolucion,
                'descripcion': pokemon.descripcion
            })
        
        # Devuelve el listado JSON
        return jsonify(lista_pokemones) 
        
    except Exception as e:
        # Esto ocurre si la tabla aún no se ha creado
        return jsonify({
            "error": "Error de conexión a la base de datos o tablas no inicializadas.",
            "detalle": str(e),
            "instruccion": "Realiza una petición POST a la ruta /db/setup para crear las tablas."
        }), 500

# Ruta para Inicializar la Base de Datos (Crear las tablas)
@app.route('/db/setup', methods=['POST'])
def setup_db():
    """Crea todas las tablas de la base de datos."""
    try:
        with app.app_context():
            db.create_all()
        return jsonify({"mensaje": "Tablas creadas exitosamente."}), 200
    except Exception as e:
        return jsonify({"error": f"Error al crear tablas: {str(e)}"}), 500

# =======================================================
# ENDPOINTS CRUD (Rutas JSON con prefijo /api)
# =======================================================

# Endpoint para obtener todos los pokémones (JSON) - Endpoint duplicado para seguir la convención /api
@app.route('/api/pokemones', methods=['GET'])
def get_pokemones():
    return get_all_pokemones_json()

@app.route('/api/pokemones/<int:id>', methods=['GET'])
def get_pokemon(id):
    pokemon = Pokemon.query.get(id)
    if pokemon is None:
        return jsonify({'msg':'Pokémon no encontrado'}), 404
    return jsonify({
        'id': pokemon.id,
        'nombre': pokemon.nombre,
        'tipo': pokemon.tipo,
        'nivel': pokemon.nivel,
        'fecha_captura': pokemon.fecha_captura,
        'evolucion': pokemon.evolucion,
        'descripcion': pokemon.descripcion
    })

# Eliminar un pokémon
@app.route('/api/pokemones/<int:id>', methods=['DELETE'])
def delete_pokemon(id):
    pokemon = Pokemon.query.get(id)
    
    if pokemon is None:
        return jsonify({'msg':'Pokémon no encontrado'}), 404
    db.session.delete(pokemon)
    db.session.commit()
    return jsonify({'msg':'Pokémon eliminado correctamente'}), 200

# Agregar nuevo pokémon
@app.route('/api/pokemones', methods=['POST'])
def insert_pokemon():
    try:
        data = request.get_json()
        
        # Verificar campos obligatorios
        campos_obligatorios = ['nombre', 'tipo', 'nivel', 'fecha_captura']
        for campo in campos_obligatorios:
            if campo not in data:
                return jsonify({'msg': f'Error: Falta el campo {campo}'}), 400
        
        nuevo_pokemon = Pokemon(
            nombre = data['nombre'],
            tipo = data['tipo'],
            nivel = data['nivel'],
            fecha_captura = data['fecha_captura'],
            evolucion = data.get('evolucion'), 
            descripcion = data.get('descripcion')
        )
        
        db.session.add(nuevo_pokemon)
        db.session.commit()
        
        return jsonify({'msg':'Pokémon agregado correctamente'}), 201
        
    except IntegrityError:
        db.session.rollback()
        return jsonify({'msg': 'Error: El Pokémon ya existe (Integrity)'}), 400
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'msg': f'Error inesperado o falta de campo: {str(e)}'}), 500

# Actualizar un pokémon
@app.route('/api/pokemones/<int:id>', methods=['PATCH'])
def update_pokemon(id):
    pokemon = Pokemon.query.get(id)
    if pokemon is None:
        return jsonify({'msg':'Pokémon no encontrado'}), 404
    
    data = request.get_json()
    
    # Lógica de actualización
    if "nombre" in data:
        pokemon.nombre = data['nombre']
    if "tipo" in data:
        pokemon.tipo = data['tipo']
    if "nivel" in data:
        pokemon.nivel = data['nivel']
    if "fecha_captura" in data:
        pokemon.fecha_captura = data['fecha_captura']
    if "evolucion" in data:
        pokemon.evolucion = data['evolucion']
    if "descripcion" in data:
        pokemon.descripcion = data['descripcion']
        
    db.session.commit()
    
    return jsonify({'msg':'Pokémon actualizado correctamente'}), 200

if __name__ == '__main__':
    app.run(debug=True)