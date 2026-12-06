from django import forms
from django.contrib.auth.models import User

from .models import Alojamiento, Comentario, Reserva


class RegistroForm(forms.ModelForm):
    password1 = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs={"placeholder": "Mínimo 8 caracteres"}),
    )
    password2 = forms.CharField(
        label="Confirma tu contraseña",
        widget=forms.PasswordInput(attrs={"placeholder": "Repite la contraseña"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # el correo es obligatorio: ahí llega la verificación
        self.fields["email"].required = True

    class Meta:
        model = User
        fields = ["username", "first_name", "email"]
        labels = {
            "username": "Nombre de usuario",
            "first_name": "Nombre",
            "email": "Correo electrónico",
        }
        widgets = {
            "username": forms.TextInput(attrs={"placeholder": "¿Cómo te conocemos?"}),
            "first_name": forms.TextInput(attrs={"placeholder": "Tu nombre"}),
            "email": forms.EmailInput(attrs={"placeholder": "tucorreo@ejemplo.com"}),
        }

    def clean_password2(self):
        p1 = self.cleaned_data.get("password1", "")
        p2 = self.cleaned_data.get("password2", "")
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("Las contraseñas no coinciden.")
        return p2

    def clean_email(self):
        email = self.cleaned_data.get("email", "")
        if email and User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya existe una cuenta con ese correo.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class ReservaForm(forms.ModelForm):
    class Meta:
        model = Reserva
        fields = ["alojamiento", "entrada", "salida", "personas"]
        widgets = {
            "entrada": forms.DateInput(attrs={"type": "date"}),
            "salida": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "input")

    def clean(self):
        cleaned = super().clean()
        entrada = cleaned.get("entrada")
        salida = cleaned.get("salida")
        if entrada and salida and salida <= entrada:
            self.add_error("salida", "La salida debe ser posterior a la entrada.")
        return cleaned


class BusquedaAlojamientoForm(forms.Form):
    q = forms.CharField(
        required=False,
        label="Destino",
        widget=forms.TextInput(attrs={"placeholder": "Cabaña junto al lago, bosque…"}),
    )
    categoria = forms.ChoiceField(
        required=False,
        label="Tipo",
        choices=[("", "Todos")] + Alojamiento.Categoria.choices,
    )
    personas = forms.ChoiceField(
        required=False,
        label="Huéspedes",
        choices=[("", "Cualquiera")] + [(str(n), str(n)) for n in range(1, 13)],
    )


class ComentarioForm(forms.ModelForm):
    class Meta:
        model = Comentario
        fields = ["texto"]
        widgets = {
            "texto": forms.Textarea(attrs={
                "rows": 3,
                "placeholder": "Comparte tu experiencia o recomendación…",
            }),
        }


class ContactoForm(forms.Form):
    """Formulario público de contacto."""
    nombre = forms.CharField(max_length=80, label="Tu nombre")
    correo = forms.EmailField(label="Tu correo electrónico")
    asunto = forms.CharField(max_length=140, label="Asunto")
    mensaje = forms.CharField(
        label="Mensaje",
        max_length=2000,
        widget=forms.Textarea(attrs={"rows": 5, "placeholder": "Cuéntanos en qué te podemos ayudar…"}),
    )


class PerfilForm(forms.ModelForm):
    """Personalización del perfil: nombre, bio, avatar y color."""
    first_name = forms.CharField(label="Nombre", max_length=60, required=False)
    last_name = forms.CharField(label="Apellidos", max_length=60, required=False)

    class Meta:
        from .models import Perfil
        model = Perfil
        fields = ["avatar", "color", "bio", "ciudad"]
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 3, "maxlength": 240,
                                         "placeholder": "Cuéntale a la Villa quién eres y qué te gusta hacer…"}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        if self.user:
            self.initial.setdefault("first_name", self.user.first_name)
            self.initial.setdefault("last_name", self.user.last_name)

    def save(self, commit=True):
        perfil = super().save(commit=False)
        if self.user:
            self.user.first_name = self.cleaned_data.get("first_name", "").strip()
            self.user.last_name = self.cleaned_data.get("last_name", "").strip()
            self.user.save()
        if commit:
            perfil.save()
        return perfil
