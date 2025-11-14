import os
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError
from dotenv import load_dotenv

# Cargar las variables de entorno
load_dotenv()

# Crear instancia de la aplicación Flask
app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'default-secret-key')

# Configuración de la base de datos PostgreSQL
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
    
    def to_dict(self):
        return {
            'id': self.id,
            'nombre': self.nombre,
            'tipo': self.tipo,
            'nivel': self.nivel,
            'fecha_captura': self.fecha_captura,
            'evolucion': self.evolucion,
            'descripcion': self.descripcion
        }

# Ruta para Inicializar la Base de Datos
@app.route('/db/setup', methods=['POST'])
def setup_db():
    """Crea todas las tablas de la base de datos."""
    try:
        db.create_all()
        return jsonify({"mensaje": "Tablas creadas exitosamente."}), 200
    except Exception as e:
        return jsonify({"error": f"Error al crear tablas: {str(e)}"}), 500

# Ruta principal
@app.route('/', methods=['GET'])
def home():
    """Ruta principal con información de la API."""
    return jsonify({
        "mensaje": "Bienvenido a la API Pokédex",
        "endpoints": {
            "inicializar_bd": "POST /db/setup",
            "obtener_pokemones": "GET /api/pokemones",
            "obtener_pokemon": "GET /api/pokemones/<id>",
            "agregar_pokemon": "POST /api/pokemones",
            "actualizar_pokemon": "PATCH /api/pokemones/<id>",
            "eliminar_pokemon": "DELETE /api/pokemones/<id>",
            "estado_api": "GET /api/health"
        }
    })

# Obtener todos los Pokémon
@app.route('/api/pokemones', methods=['GET'])
def get_all_pokemones():
    """
    Ruta principal. Devuelve todos los pokémones en formato JSON.
    """
    try:
        pokemones = Pokemon.query.order_by(Pokemon.id).all()
        lista_pokemones = [pokemon.to_dict() for pokemon in pokemones]
        
        return jsonify({
            "total": len(lista_pokemones),
            "pokemones": lista_pokemones
        }), 200
        
    except Exception as e:
        return jsonify({
            "error": "Error de conexión a la base de datos o tablas no inicializadas.",
            "detalle": str(e),
            "instruccion": "Realiza una petición POST a la ruta /db/setup para crear las tablas."
        }), 500

# Obtener un Pokémon específico por ID
@app.route('/api/pokemones/<int:id>', methods=['GET'])
def get_pokemon(id):
    pokemon = Pokemon.query.get(id)
    if pokemon is None:
        return jsonify({'msg': 'Pokémon no encontrado'}), 404
    
    return jsonify(pokemon.to_dict()), 200

# Agregar nuevo Pokémon
@app.route('/api/pokemones', methods=['POST'])
def insert_pokemon():
    try:
        data = request.get_json()
        
        # Validar campos obligatorios
        campos_obligatorios = ['nombre', 'tipo', 'nivel', 'fecha_captura']
        for campo in campos_obligatorios:
            if campo not in data or not data[campo]:
                return jsonify({'msg': f'Error: El campo {campo} es obligatorio'}), 400
        
        # Crear nuevo Pokémon
        nuevo_pokemon = Pokemon(
            nombre=data['nombre'],
            tipo=data['tipo'],
            nivel=data['nivel'],
            fecha_captura=data['fecha_captura'],
            evolucion=data.get('evolucion', ''),
            descripcion=data.get('descripcion', '')
        )
        
        db.session.add(nuevo_pokemon)
        db.session.commit()
        
        return jsonify({
            'msg': 'Pokémon agregado exitosamente a tu Pokédex!',
            'pokemon': nuevo_pokemon.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'msg': f'Error inesperado: {str(e)}'}), 500

# Actualizar un Pokémon
@app.route('/api/pokemones/<int:id>', methods=['PATCH', 'PUT'])
def update_pokemon(id):
    pokemon = Pokemon.query.get(id)
    if pokemon is None:
        return jsonify({'msg': 'Pokémon no encontrado'}), 404
    
    try:
        data = request.get_json()
        
        # Validar que al menos un campo sea proporcionado
        if not data:
            return jsonify({'msg': 'Error: No se proporcionaron datos para actualizar'}), 400
        
        # Campos permitidos para actualización
        campos_permitidos = ['nombre', 'tipo', 'nivel', 'fecha_captura', 'evolucion', 'descripcion']
        
        # Actualizar solo los campos proporcionados
        for campo in campos_permitidos:
            if campo in data:
                setattr(pokemon, campo, data[campo])
        
        # Validar campos obligatorios después de la actualización
        if not pokemon.nombre or not pokemon.tipo or not pokemon.nivel or not pokemon.fecha_captura:
            return jsonify({'msg': 'Error: Los campos nombre, tipo, nivel y fecha_captura son obligatorios'}), 400
        
        db.session.commit()
        
        return jsonify({
            'msg': 'Pokémon actualizado exitosamente!',
            'pokemon': pokemon.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'msg': f'Error inesperado: {str(e)}'}), 500

# Eliminar un Pokémon
@app.route('/api/pokemones/<int:id>', methods=['DELETE'])
def delete_pokemon(id):
    pokemon = Pokemon.query.get(id)
    
    if pokemon is None:
        return jsonify({'msg': 'Pokémon no encontrado'}), 404
    
    try:
        db.session.delete(pokemon)
        db.session.commit()
        return jsonify({'msg': 'Pokémon liberado exitosamente!'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'msg': f'Error al eliminar Pokémon: {str(e)}'}), 500

# Ruta de verificación de salud de la API
@app.route('/api/health', methods=['GET'])
def health_check():
    """Verifica el estado de la API y la base de datos."""
    try:
        # Intentar contar los pokémones para verificar la conexión a la BD
        count = Pokemon.query.count()
        return jsonify({
            'status': 'healthy',
            'database': 'connected',
            'total_pokemones': count,
            'mensaje': 'API Pokédex funcionando correctamente'
        }), 200
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'database': 'disconnected',
            'error': str(e)
        }), 500

if __name__ == '__main__':
    app.run(debug=True)