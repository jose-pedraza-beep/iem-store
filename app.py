import os
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_login import LoginManager, current_user, login_required, login_user, logout_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from google import genai
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# Cargar variables de entorno
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'tu-clave-secreta-aqui')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Inicializar base de datos
db = SQLAlchemy(app)

# Configurar Google Gemini con la nueva API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
gemini_client = None

if GEMINI_API_KEY:
    try:
        gemini_client = genai.Client(api_key=GEMINI_API_KEY)
        print("✅ Google Gemini configurado con la nueva API")
    except Exception as e:
        print(f"❌ Error configurando Gemini: {e}")
        gemini_client = None
else:
    print("⚠️  GEMINI_API_KEY no encontrada")

# Modelos - VERSIÓN SIMPLIFICADA Y COMPATIBLE
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Flask-Login requiere estos métodos pero NO la columna is_active
    @property
    def is_active(self):
        return True
    
    @property
    def is_authenticated(self):
        return True
    
    @property
    def is_anonymous(self):
        return False

    def get_id(self):
        return str(self.id)

class Producto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    precio = db.Column(db.Float, nullable=False)
    descripcion = db.Column(db.Text)
    imagen = db.Column(db.String(200))
    stock = db.Column(db.Integer, default=0)
    categoria = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Carrito(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    producto_id = db.Column(db.Integer, db.ForeignKey('producto.id'), nullable=False)
    cantidad = db.Column(db.Integer, default=1)
    agregado_en = db.Column(db.DateTime, default=datetime.utcnow)
    
    producto = db.relationship('Producto', backref='en_carritos')

# Configurar login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Crear datos de ejemplo
def crear_datos_ejemplo():
    # Verificar si ya existen productos
    existe_producto = Producto.query.first()
    if existe_producto:
        print(f"⚠️ Ya existen {Producto.query.count()} productos en la BD")
        return
    
    print("🔄 Creando 18 productos de ejemplo...")
    
    productos = [
        Producto(
            nombre="IEM Pro X",
            precio=199.99,
            descripcion="Sonido equilibrado para profesionales con drivers balanced armature, ideal para músicos y productores",
            imagen="iem-pro-x.jpg",
            stock=15,
            categoria="profesional"
        ),
        Producto(
            nombre="IEM Bass Plus", 
            precio=149.99,
            descripcion="Bass potente para música electrónica y hip-hop, con graves profundos y definidos",
            imagen="iem-bass-plus.jpg",
            stock=20,
            categoria="bass"
        ),
        Producto(
            nombre="IEM Crystal Clear",
            precio=299.99,
            descripcion="Máxima claridad y detalle para audiófilos, respuesta de frecuencia extendida 10Hz-40kHz",
            imagen="iem-crystal.jpg", 
            stock=10,
            categoria="premium"
        ),
        Producto(
            nombre="IEM Gaming Pro",
            precio=179.99,
            descripcion="Especial para gaming con sonido surround virtual y micrófono desmontable incluido",
            imagen="iem-gaming.jpg",
            stock=12,
            categoria="gaming"
        ),
        Producto(
            nombre="IEM Studio Reference",
            precio=249.99,
            descripcion="Respuesta plana ideal para producción musical y mezcla profesional, fidelidad de estudio",
            imagen="iem-studio.jpg",
            stock=8,
            categoria="estudio"
        ),
        Producto(
            nombre="IEM Travel Lite",
            precio=99.99,
            descripcion="Compactos y cómodos para uso diario y viajes, con cancelación de ruido pasiva",
            imagen="iem-travel.jpg",
            stock=25,
            categoria="viaje"               
        ),
        Producto(
            nombre="THIEAUDIO Hype 4",
            precio=299.99,
            descripcion="2 controladores dinámicos + 4 balanced armature. Sonido equilibrado con bajos potentes y agudos cristalinos. Ideal para audiófilos exigentes.",
            imagen="hype4.jpg",
            stock=15,
            categoria="premium"
        ),
        Producto(
            nombre="TANGZU NEZHA", 
            precio=189.99,
            descripcion="1 controlador dinámico + 2 balanced armature. Excelente para gaming y producción musical con sonido envolvente.",
            imagen="nezha.jpg",
            stock=12,
            categoria="gaming"
        ),
        Producto(
            nombre="MOONDROP Blessing 3",
            precio=349.99,
            descripcion="4 balanced armature + 1 controlador dinámico. Referencia en sonido neutral y detallado para estudio profesional.",
            imagen="blessing3.jpg",
            stock=8,
            categoria="estudio"
        ),
        Producto(
            nombre="7Hz Timeless",
            precio=249.99,
            descripcion="Controlador planar magnético. Respuesta rápida y sonido extremadamente detallado para experiencia auditiva premium.",
            imagen="timeless.jpg",
            stock=10,
            categoria="premium"
        ),
        Producto(
            nombre="LINSOUL TANGZU Fudu",
            precio=159.99,
            descripcion="2 controladores dinámicos. Enfoque en bajos profundos y respuesta emocional, perfecto para música electrónica.",
            imagen="fudu.jpg",
            stock=18,
            categoria="bass"
        ),
        Producto(
            nombre="SHUOER S12 Pro",
            precio=179.99,
            descripcion="Controlador planar profesional. Sonido técnico y analítico ideal para críticos de audio y mezcladores.",
            imagen="s12pro.jpg",
            stock=14,
            categoria="profesional"
        ),
        Producto(
            nombre="TRUTHEAR x Crinacle Zero",
            precio=69.99,
            descripcion="1 controlador dinámico + 2 balanced armature. Tuning profesional accesible para principiantes serios.",
            imagen="truthear.jpg",
            stock=25,
            categoria="estudio"
        ),
        Producto(
            nombre="LETSHEURER S12",
            precio=149.99,
            descripcion="Controlador planar de 14.8mm. Gran valor por precio, sonido envolvente para uso diario intensivo.",
            imagen="s12.jpg",
            stock=16,
            categoria="premium"
        ),
        Producto(
            nombre="KZ ZS10 Pro X",
            precio=49.99,
            descripcion="4 balanced armature + 1 controlador dinámico. Sonido V-shaped energético, ideal para viajes y deportes.",
            imagen="zs10pro.jpg",
            stock=30,
            categoria="viaje"
        ),
        Producto(
            nombre="FIIO FH3",
            precio=129.99,
            descripcion="2 balanced armature + 1 controlador dinámico. Balance perfecto entre musicalidad y detalle para uso mixto.",
            imagen="fh3.jpg",
            stock=11,
            categoria="profesional"
        ),
        Producto(
            nombre="BLON BL-03",
            precio=39.99,
            descripcion="1 controlador dinámico. Sonido cálido y musical, excelente para escucha casual y largas sesiones.",
            imagen="bl03.jpg",
            stock=22,
            categoria="viaje"
        ),
        Producto(
            nombre="SENNHEISER IE 200",
            precio=149.99,
            descripcion="Controlador dinámico de 7mm. Calidad de sonido alemana, cómodos y versátiles para cualquier género.",
            imagen="ie200.jpg",
            stock=9,
            categoria="premium"
        )
    ]
    
    try:
        db.session.add_all(productos)
        db.session.commit()
        print(f"✅ {len(productos)} productos creados exitosamente")
    except Exception as e:
        print(f"❌ Error creando productos: {e}")
        db.session.rollback()
        db.session.add_all(productos)
        db.session.commit()
        print("✅ Datos de ejemplo creados")

# Función para inicializar/reiniciar la base de datos
def inicializar_bd():
    try:
        # Eliminar todas las tablas existentes
        db.drop_all()
        # Crear todas las tablas con el esquema nuevo
        db.create_all()
        # Crear datos de ejemplo
        crear_datos_ejemplo()
        print("✅ Base de datos inicializada correctamente")
    except Exception as e:
        print(f"❌ Error inicializando BD: {e}")

# Rutas de autenticación
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        
        if user and check_password_hash(user.password, password):
            login_user(user)
            flash('¡Inicio de sesión exitoso!', 'success')
            return redirect(url_for('inicio'))
        else:
            flash('Credenciales incorrectas', 'error')
    
    return render_template('login.html')
@app.route('/crear-todos-productos')
def crear_todos_productos():
    # Eliminar productos existentes
    Producto.query.delete()
    
    # Crear nuevos productos
    crear_datos_ejemplo()
    
    total = Producto.query.count()
    flash(f'✅ Se crearon {total} productos en la base de datos', 'success')
    return redirect(url_for('debug_productos'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        name = request.form.get('name')
        password = request.form.get('password')
        
        if User.query.filter_by(email=email).first():
            flash('El email ya está registrado', 'error')
            return redirect(url_for('register'))
        
        new_user = User(
            email=email,
            name=name,
            password=generate_password_hash(password, method='pbkdf2:sha256')
        )
        
        db.session.add(new_user)
        db.session.commit()
        
        flash('¡Registro exitoso! Ahora puedes iniciar sesión', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Sesión cerrada exitosamente', 'info')
    return redirect(url_for('inicio'))

# Ruta para reiniciar la base de datos (solo para desarrollo)
@app.route('/reiniciar-bd')
def reiniciar_bd():
    if app.debug:  # Solo en modo desarrollo
        inicializar_bd()
        flash('Base de datos reiniciada', 'info')
    return redirect(url_for('inicio'))

# Rutas principales
@app.route('/')
def inicio():
    productos = Producto.query.limit(6).all()
    return render_template('index.html', productos=productos)

@app.route('/productos')
def productos():
    categoria = request.args.get('categoria')
    if categoria:
        productos = Producto.query.filter_by(categoria=categoria).all()
    else:
        productos = Producto.query.all()
    return render_template('productos.html', productos=productos)

@app.route('/producto/<int:producto_id>')
def detalle_producto(producto_id):
    producto = Producto.query.get_or_404(producto_id)
    productos_relacionados = Producto.query.filter(
        Producto.categoria == producto.categoria,
        Producto.id != producto.id
    ).limit(3).all()
    return render_template('detalle_producto.html', 
                         producto=producto, 
                         productos_relacionados=productos_relacionados)

# Sistema de carrito
@app.route('/carrito')
@login_required
def ver_carrito():
    items_carrito = Carrito.query.filter_by(user_id=current_user.id).all()
    total = sum(item.producto.precio * item.cantidad for item in items_carrito)
    return render_template('carrito.html', carrito=items_carrito, total=total)

@app.route('/agregar-carrito/<int:producto_id>', methods=['POST'])
@login_required
def agregar_carrito(producto_id):
    producto = Producto.query.get_or_404(producto_id)
    
    if producto.stock <= 0:
        flash('Producto agotado', 'error')
        return redirect(request.referrer or url_for('productos'))
    
    item_existente = Carrito.query.filter_by(
        user_id=current_user.id, 
        producto_id=producto_id
    ).first()
    
    if item_existente:
        if item_existente.cantidad < producto.stock:
            item_existente.cantidad += 1
        else:
            flash('No hay suficiente stock disponible', 'error')
            return redirect(request.referrer or url_for('productos'))
    else:
        nuevo_item = Carrito(
            user_id=current_user.id,
            producto_id=producto_id,
            cantidad=1
        )
        db.session.add(nuevo_item)
    
    db.session.commit()
    flash('Producto agregado al carrito', 'success')
    return redirect(request.referrer or url_for('productos'))

@app.route('/actualizar-carrito/<int:item_id>', methods=['POST'])
@login_required
def actualizar_carrito(item_id):
    item = Carrito.query.get_or_404(item_id)
    nueva_cantidad = int(request.form.get('cantidad', 1))
    
    if nueva_cantidad <= 0:
        db.session.delete(item)
    elif nueva_cantidad <= item.producto.stock:
        item.cantidad = nueva_cantidad
    else:
        flash('No hay suficiente stock disponible', 'error')
    
    db.session.commit()
    return redirect(url_for('ver_carrito'))

@app.route('/eliminar-carrito/<int:item_id>')
@login_required
def eliminar_carrito(item_id):
    item = Carrito.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash('Producto eliminado del carrito', 'info')
    return redirect(url_for('ver_carrito'))

# Sistema de checkout
@app.route('/checkout')
@login_required
def checkout():
    items_carrito = Carrito.query.filter_by(user_id=current_user.id).all()
    if not items_carrito:
        flash('Tu carrito está vacío', 'warning')
        return redirect(url_for('ver_carrito'))
    
    total = sum(item.producto.precio * item.cantidad for item in items_carrito)
    return render_template('checkout.html', carrito=items_carrito, total=total)

@app.route('/procesar-orden', methods=['POST'])
@login_required
def procesar_orden():
    items_carrito = Carrito.query.filter_by(user_id=current_user.id).all()
    
    if not items_carrito:
        return jsonify({'error': 'Carrito vacío'}), 400
    
    # Verificar stock
    for item in items_carrito:
        if item.cantidad > item.producto.stock:
            flash(f'No hay suficiente stock de {item.producto.nombre}', 'error')
            return redirect(url_for('ver_carrito'))
    
    # Crear orden (simulada)
    total = sum(item.producto.precio * item.cantidad for item in items_carrito)
    
    # Actualizar stock
    for item in items_carrito:
        item.producto.stock -= item.cantidad
    
    # Limpiar carrito
    Carrito.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    
    flash(f'¡Orden procesada exitosamente! Total: ${total:.2f}', 'success')
    return jsonify({'orden_id': 12345, 'total': total})

# ASISTENTE IA CON NUEVA API DE GEMINI
@app.route('/reiniciar-bd-completa')
def reiniciar_bd_completa():
    if app.debug:
        db.drop_all()
        db.create_all()
        crear_datos_ejemplo()
        flash('Base de datos reiniciada completamente con 18 productos', 'success')
    return redirect(url_for('productos'))
@app.route('/debug-productos')
def debug_productos():
    # Verificar cuántos productos hay realmente
    total_productos = Producto.query.count()
    productos = Producto.query.all()
    
    resultado = f"""
    <h1>Debug - Productos en BD</h1>
    <p>Total en BD: {total_productos}</p>
    <h3>Lista de productos:</h3>
    <ul>
    """
    for p in productos:
        resultado += f"<li>{p.id}: {p.nombre} - ${p.precio} - {p.categoria}</li>"
    resultado += "</ul>"
    
    return resultado
@app.route('/api/chat', methods=['POST'])
def asistente_ia():
    try:
        data = request.json
        mensaje_usuario = data.get('mensaje', '')
        
        # Obtener productos de la base de datos
        productos = Producto.query.all()
        
        # Usar Google Gemini si está disponible
        if gemini_client:
            try:
                # Preparar información de productos para el contexto
                info_productos = "\n".join([
                    f"- {p.nombre} (${p.precio}): {p.descripcion} [Categoría: {p.categoria}, Stock: {p.stock}]" 
                    for p in productos
                ])
                
                prompt = f"""
                Eres un asistente virtual especializado en audífonos IEM (In-Ear Monitors) para una tienda online llamada "IEM Store".

                INFORMACIÓN DE PRODUCTOS DISPONIBLES EN LA TIENDA:
                {info_productos}

                Tu personalidad:
                - Eres entusiasta sobre el audio de calidad
                - Eres amable, servicial y profesional  
                - Recomiendas productos específicos de nuestra tienda cuando sea posible
                - Explicas características técnicas de forma sencilla
                - Ayudas a encontrar el IEM perfecto según las necesidades del cliente
                - Usa emojis apropiados para hacer la conversación más agradable

                Responde de manera ÚTIL, ESPECÍFICA y AMIGABLE en español.

                Pregunta del cliente: {mensaje_usuario}
                """
                
                response = gemini_client.models.generate_content(
                    model="gemini-2.0-flash",
                    contents=prompt
                )
                
                return jsonify({
                    'respuesta': response.text,
                    'fuente': 'gemini'
                })
                
            except Exception as e:
                print(f"Error Gemini: {e}")
                # Fallback a sistema local
                return jsonify({
                    'respuesta': generar_respuesta_local(mensaje_usuario, productos),
                    'fuente': 'local'
                })
        else:
            # Solo sistema local
            return jsonify({
                'respuesta': generar_respuesta_local(mensaje_usuario, productos),
                'fuente': 'local'
            })
            
    except Exception as e:
        print(f"Error general en asistente IA: {e}")
        return jsonify({
            'respuesta': "¡Hola! Soy tu asistente de IEMs. ¿En qué puedo ayudarte?",
            'fuente': 'error'
        })

def generar_respuesta_local(mensaje, productos):
    """Sistema de fallback local cuando Gemini no está disponible"""
    mensaje = mensaje.lower()
    
    if any(palabra in mensaje for palabra in ['recomienda', 'recomendación', 'recomiéndame']):
        if 'gaming' in mensaje:
            gaming = [p for p in productos if p.categoria == 'gaming']
            if gaming:
                return f"🎮 Para gaming te recomiendo el **{gaming[0].nombre}** (${gaming[0].precio}) - {gaming[0].descripcion}"
        
        elif 'producción' in mensaje or 'musical' in mensaje or 'estudio' in mensaje:
            estudio = [p for p in productos if p.categoria == 'estudio']
            if estudio:
                return f"🎛️ Para producción musical: **{estudio[0].nombre}** (${estudio[0].precio}) - {estudio[0].descripcion}"
        
        elif 'bass' in mensaje or 'electrónica' in mensaje:
            bass = [p for p in productos if p.categoria == 'bass']
            if bass:
                return f"🎵 Para música electrónica: **{bass[0].nombre}** (${bass[0].precio}) - {bass[0].descripcion}"
        
        else:
            recomendaciones = [f"• **{p.nombre}** (${p.precio})" for p in productos[:3]]
            return "**Te recomiendo:**\n\n" + "\n".join(recomendaciones)
    
    elif any(palabra in mensaje for palabra in ['precio', 'cuesta']):
        precios = [f"• {p.nombre}: **${p.precio}**" for p in productos]
        return "**Precios:**\n\n" + "\n".join(precios)
    
    elif 'hola' in mensaje:
        return "¡Hola! 👋 Soy tu asistente de IEMs. ¿En qué puedo ayudarte?"
    
    else:
        return "Puedo ayudarte con recomendaciones, precios e información de productos. ¿Qué necesitas?"

# Inicializar la aplicación
with app.app_context():
    try:
        # Intentar crear la base de datos
        db.create_all()
        crear_datos_ejemplo()
        print("✅ Base de datos creada correctamente")
    except Exception as e:
        print(f"❌ Error creando BD: {e}")
        print("💡 Elimina manualmente el archivo database.db y reinicia la aplicación")

if __name__ == '__main__':
    app.run(debug=True)