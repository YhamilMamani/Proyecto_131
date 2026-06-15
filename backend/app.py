from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta

app = Flask(__name__)
CORS(app, origins="*")

DB_USER     = 'root'
DB_PASSWORD = ''
DB_HOST     = 'localhost'
DB_PORT     = '3306'
DB_NAME     = 'tramite_db'

app.config['SQLALCHEMY_DATABASE_URI'] = (
    f'mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}'
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY']           = 'tramites-secret-key-2024'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=8)

db  = SQLAlchemy(app)
jwt = JWTManager(app)


class Usuario(db.Model):
    __tablename__ = 'usuarios'
    id                      = db.Column(db.Integer, primary_key=True)
    nombre_completo         = db.Column(db.String(100), nullable=False)
    registro_universitario  = db.Column(db.String(20))
    email                   = db.Column(db.String(120), unique=True, nullable=False)
    password                = db.Column(db.String(255), nullable=False)
    rol                     = db.Column(db.Enum('estudiante', 'administrador'), default='estudiante')
    solicitudes             = db.relationship('Solicitud', backref='estudiante', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'nombre': self.nombre_completo,
            'correo': self.email,
            'rol': self.rol
        }


class TipoTramite(db.Model):
    __tablename__ = 'tipos_tramite'
    id             = db.Column(db.Integer, primary_key=True)
    nombre_tramite = db.Column(db.String(100), nullable=False)
    descripcion    = db.Column(db.String(255))
    solicitudes    = db.relationship('Solicitud', backref='tipo', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'nombre': self.nombre_tramite,
            'descripcion': self.descripcion
        }


class Solicitud(db.Model):
    __tablename__ = 'solicitudes'
    id                        = db.Column(db.Integer, primary_key=True)
    usuario_id                = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)
    tramite_id                = db.Column(db.Integer, db.ForeignKey('tipos_tramite.id'), nullable=False)
    motivo_justificacion      = db.Column(db.Text, nullable=False)
    documento_adjunto         = db.Column(db.String(255))
    fecha_creacion            = db.Column(db.DateTime, default=datetime.utcnow)
    estado                    = db.Column(db.Enum('pendiente','en_proceso','resuelto','rechazado'), default='pendiente')
    observaciones_administrador = db.Column(db.Text)

    def to_dict(self):
        return {
            'id': self.id,
            'titulo': self.motivo_justificacion[:50] if self.motivo_justificacion else '',
            'descripcion': self.motivo_justificacion,
            'estado': self.estado,
            'respuesta': self.observaciones_administrador,
            'fecha_creacion': self.fecha_creacion.isoformat(),
            'fecha_actualizacion': self.fecha_creacion.isoformat(),
            'usuario_id': self.usuario_id,
            'estudiante': self.estudiante.nombre_completo if self.estudiante else None,
            'tipo_id': self.tramite_id,
            'tipo': self.tipo.nombre_tramite if self.tipo else None,
        }


@app.route('/api/auth/registro', methods=['POST'])
def registro():
    data = request.get_json()
    if not data or not all(k in data for k in ('nombre', 'correo', 'password')):
        return jsonify({'error': 'Datos incompletos'}), 400
    if Usuario.query.filter_by(email=data['correo']).first():
        return jsonify({'error': 'El correo ya está registrado'}), 409
    u = Usuario(
        nombre_completo=data['nombre'],
        email=data['correo'],
        password=generate_password_hash(data['password']),
        rol=data.get('rol', 'estudiante')
    )
    db.session.add(u)
    db.session.commit()
    return jsonify({'mensaje': 'Usuario registrado', 'usuario': u.to_dict()}), 201


@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data or not all(k in data for k in ('correo', 'password')):
        return jsonify({'error': 'Correo y contraseña requeridos'}), 400
    u = Usuario.query.filter_by(email=data['correo']).first()
    if not u or not check_password_hash(u.password, data['password']):
        return jsonify({'error': 'Credenciales inválidas'}), 401
    token = create_access_token(identity={'id': u.id, 'rol': u.rol, 'nombre': u.nombre_completo})
    return jsonify({'token': token, 'usuario': u.to_dict()}), 200


@app.route('/api/usuarios', methods=['GET'])
@jwt_required()
def get_usuarios():
    if get_jwt_identity()['rol'] != 'administrador':
        return jsonify({'error': 'Acceso denegado'}), 403
    return jsonify([u.to_dict() for u in Usuario.query.all()]), 200


@app.route('/api/tipos', methods=['GET'])
def get_tipos():
    return jsonify([t.to_dict() for t in TipoTramite.query.all()]), 200


@app.route('/api/tipos', methods=['POST'])
@jwt_required()
def crear_tipo():
    if get_jwt_identity()['rol'] != 'administrador':
        return jsonify({'error': 'Acceso denegado'}), 403
    data = request.get_json()
    t = TipoTramite(nombre_tramite=data['nombre'], descripcion=data.get('descripcion', ''))
    db.session.add(t)
    db.session.commit()
    return jsonify(t.to_dict()), 201


@app.route('/api/solicitudes', methods=['GET'])
@jwt_required()
def get_solicitudes():
    identity    = get_jwt_identity()
    estado      = request.args.get('estado')
    tipo_id     = request.args.get('tipo_id')
    fecha_desde = request.args.get('fecha_desde')

    query = Solicitud.query
    if identity['rol'] == 'estudiante':
        query = query.filter_by(usuario_id=identity['id'])
    if estado:
        query = query.filter_by(estado=estado)
    if tipo_id:
        query = query.filter_by(tramite_id=tipo_id)
    if fecha_desde:
        try:
            query = query.filter(Solicitud.fecha_creacion >= datetime.fromisoformat(fecha_desde))
        except ValueError:
            pass

    return jsonify([s.to_dict() for s in query.order_by(Solicitud.fecha_creacion.desc()).all()]), 200


@app.route('/api/solicitudes/<int:id>', methods=['GET'])
@jwt_required()
def get_solicitud(id):
    identity  = get_jwt_identity()
    solicitud = Solicitud.query.get_or_404(id)
    if identity['rol'] == 'estudiante' and solicitud.usuario_id != identity['id']:
        return jsonify({'error': 'Acceso denegado'}), 403
    return jsonify(solicitud.to_dict()), 200


@app.route('/api/solicitudes', methods=['POST'])
@jwt_required()
def crear_solicitud():
    identity = get_jwt_identity()
    data = request.get_json()
    if not data or not all(k in data for k in ('titulo', 'descripcion', 'tipo_id')):
        return jsonify({'error': 'Datos incompletos'}), 400
    s = Solicitud(
        motivo_justificacion=data['descripcion'],
        tramite_id=data['tipo_id'],
        usuario_id=identity['id']
    )
    db.session.add(s)
    db.session.commit()
    return jsonify(s.to_dict()), 201


@app.route('/api/solicitudes/<int:id>', methods=['PUT'])
@jwt_required()
def actualizar_solicitud(id):
    identity  = get_jwt_identity()
    solicitud = Solicitud.query.get_or_404(id)

    if identity['rol'] == 'estudiante':
        if solicitud.usuario_id != identity['id']:
            return jsonify({'error': 'Acceso denegado'}), 403
        if solicitud.estado != 'pendiente':
            return jsonify({'error': 'Solo se pueden editar solicitudes pendientes'}), 400

    data = request.get_json()
    if identity['rol'] == 'administrador':
        if 'estado'    in data: solicitud.estado                    = data['estado']
        if 'respuesta' in data: solicitud.observaciones_administrador = data['respuesta']
    if 'descripcion' in data: solicitud.motivo_justificacion = data['descripcion']
    if 'tipo_id'     in data: solicitud.tramite_id           = data['tipo_id']

    db.session.commit()
    return jsonify(solicitud.to_dict()), 200


@app.route('/api/solicitudes/<int:id>', methods=['DELETE'])
@jwt_required()
def eliminar_solicitud(id):
    identity  = get_jwt_identity()
    solicitud = Solicitud.query.get_or_404(id)
    if identity['rol'] == 'estudiante' and solicitud.usuario_id != identity['id']:
        return jsonify({'error': 'Acceso denegado'}), 403
    db.session.delete(solicitud)
    db.session.commit()
    return jsonify({'mensaje': 'Solicitud eliminada'}), 200


@app.route('/api/consultas/resumen', methods=['GET'])
@jwt_required()
def resumen():
    identity = get_jwt_identity()
    base = Solicitud.query if identity['rol'] == 'administrador' \
           else Solicitud.query.filter_by(usuario_id=identity['id'])

    por_tipo = db.session.query(
        TipoTramite.nombre_tramite,
        db.func.count(Solicitud.id).label('cantidad')
    ).join(Solicitud).group_by(TipoTramite.nombre_tramite).all()

    return jsonify({
        'total': base.count(),
        'por_estado': {
            'pendiente':  base.filter_by(estado='pendiente').count(),
            'en_proceso': base.filter_by(estado='en_proceso').count(),
            'resuelto':   base.filter_by(estado='resuelto').count(),
            'rechazado':  base.filter_by(estado='rechazado').count(),
        },
        'por_tipo': [{'tipo': r[0], 'cantidad': r[1]} for r in por_tipo]
    }), 200


@app.route('/api/consultas/frecuentes', methods=['GET'])
@jwt_required()
def frecuentes():
    if get_jwt_identity()['rol'] != 'administrador':
        return jsonify({'error': 'Acceso denegado'}), 403
    rows = db.session.query(
        Usuario.nombre_completo,
        Usuario.email,
        db.func.count(Solicitud.id).label('total')
    ).join(Solicitud).group_by(Usuario.id).order_by(db.desc('total')).limit(10).all()
    return jsonify([{'nombre': r[0], 'correo': r[1], 'total_solicitudes': r[2]} for r in rows]), 200


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000)