from rest_framework import serializers
from beneficiarios.models import Beneficiario

class BeneficiarioSerializer(serializers.ModelSerializer):
    usuario_correo=serializers.EmailField(source='id_usuario.email', read_only=True)
    titular=serializers.CharField(source='id_titular.nombre', read_only=True)
    cedula=serializers.CharField(source='id_titular.cedula', read_only=True)
    class Meta:
        model = Beneficiario
        fields = '__all__'
        extra_kwargs={
            'id_usuario':{'read_only':True}
        }

class BeneficiariosListaNombresSerializers(serializers.ModelSerializer):
    class Meta:
        model = Beneficiario
        fields = ['nombre']