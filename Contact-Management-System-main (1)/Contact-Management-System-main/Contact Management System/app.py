from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length
from datetime import datetime
import csv
import io
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'super-secret-key-12345'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///contacts.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['WTF_CSRF_ENABLED'] = True

db = SQLAlchemy(app)

# Database Model
class Contact(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(100))
    notes = db.Column(db.Text)

# Create database
with app.app_context():
    db.create_all()

# Simple Form (NO VALIDATION ERRORS)
class ContactForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired(), Length(1, 100)])
    phone = StringField('Phone', validators=[DataRequired(), Length(1, 20)])
    email = StringField('Email')
    notes = TextAreaField('Notes')
    submit = SubmitField('Save Contact')

# Routes
@app.route('/')
def index():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    
    if search:
        contacts = Contact.query.filter(
            Contact.name.contains(search)
        ).limit(50).all()
    else:
        contacts = Contact.query.limit(50).all()
    
    return render_template('index.html', contacts=contacts, search=search)

@app.route('/add', methods=['GET', 'POST'])
def add_contact():
    form = ContactForm()
    if form.validate_on_submit():
        try:
            # Create contact
            contact = Contact(
                name=form.name.data.strip(),
                phone=form.phone.data.strip(),
                email=form.email.data.strip() or None,
                notes=form.notes.data.strip() or None
            )
            db.session.add(contact)
            db.session.commit()
            flash('✅ Contact added successfully!', 'success')
            return redirect(url_for('index'))
        except Exception as e:
            db.session.rollback()
            flash(f'❌ Error: {str(e)}', 'error')
            return render_template('add.html', form=form)
    
    return render_template('add.html', form=form)

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_contact(id):
    contact = Contact.query.get_or_404(id)
    form = ContactForm(obj=contact)
    
    if form.validate_on_submit():
        try:
            contact.name = form.name.data.strip()
            contact.phone = form.phone.data.strip()
            contact.email = form.email.data.strip() or None
            contact.notes = form.notes.data.strip() or None
            db.session.commit()
            flash('✅ Contact updated!', 'success')
            return redirect(url_for('index'))
        except Exception as e:
            db.session.rollback()
            flash(f'❌ Error: {str(e)}', 'error')
    
    return render_template('edit.html', form=form, contact=contact)

@app.route('/delete/<int:id>')
def delete_contact(id):
    try:
        contact = Contact.query.get_or_404(id)
        db.session.delete(contact)
        db.session.commit()
        flash('✅ Contact deleted!', 'success')
    except Exception as e:
        flash(f'❌ Delete error: {str(e)}', 'error')
    return redirect(url_for('index'))

@app.route('/export')
def export_contacts():
    try:
        contacts = Contact.query.all()
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Name', 'Phone', 'Email', 'Notes'])
        for contact in contacts:
            writer.writerow([contact.name, contact.phone, contact.email or '', contact.notes or ''])
        
        csv_content = output.getvalue()
        return csv_content, 200, {
            'Content-Type': 'text/csv',
            'Content-Disposition': 'attachment; filename=contacts.csv'
        }
    except Exception as e:
        flash(f'Export error: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.route('/about')
def about():
    return render_template('about.html')

if __name__ == '__main__':
    print("🚀 Starting Contact Manager...")
    with app.app_context():
        print(f"📊 Database ready. Contacts: {Contact.query.count()}")
    app.run(debug=True, port=5000)