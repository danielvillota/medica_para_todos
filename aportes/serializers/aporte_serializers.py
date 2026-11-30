from rest_framework import serializers
from aportes.models import Aporte
from bodega.models import Papeleria
from django.db import transaction

class AporteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Aporte
        fields = '__all__'
        extra_kwargs = {
            'id_usuario': {'read_only': True}
        }
    
    def validate(self, attrs):

        recibo = attrs.get(
            'recibo',
            self.instance.recibo if self.instance else None
        )

        asesor = attrs.get(
            'id_asesor',
            self.instance.id_asesor if self.instance else None
        )

        papeleria = Papeleria.objects.filter(
            tipo_documento=3,
            valor=recibo,
            id_asesor=asesor
        ).first()

        if not papeleria:
            raise serializers.ValidationError({
                'recibo': 'El recibo no pertenece al asesor seleccionado.'
            })

        # Si ya está asignado, solo se permite conservarlo
        # cuando es el recibo del aporte que estamos modificando.
        es_mismo_recibo = (
            self.instance is not None
            and self.instance.recibo == recibo
            and self.instance.id_asesor_id == asesor.id
        )

        if papeleria.is_asignado and not es_mismo_recibo:
            raise serializers.ValidationError({
                'recibo': 'Este recibo ya fue utilizado.'
            })

        return attrs

    def create(self, validated_data):

        with transaction.atomic():

            recibo = validated_data['recibo']
            asesor = validated_data['id_asesor']

            papeleria = Papeleria.objects.select_for_update().filter(
                tipo_documento=3,
                valor=recibo,
                id_asesor=asesor
            ).first()

            if not papeleria:
                raise serializers.ValidationError({
                    'recibo': 'El recibo no pertenece al asesor seleccionado.'
                })

            if papeleria.is_asignado:
                raise serializers.ValidationError({
                    'recibo': 'Este recibo ya fue utilizado.'
                })

            aporte = super().create(validated_data)

            papeleria.is_asignado = True
            papeleria.save(update_fields=['is_asignado'])

            return aporte

    def update(self, instance, validated_data):

        with transaction.atomic():

            recibo_anterior = instance.recibo
            asesor_anterior = instance.id_asesor

            nuevo_recibo = validated_data.get(
                'recibo',
                recibo_anterior
            )

            nuevo_asesor = validated_data.get(
                'id_asesor',
                asesor_anterior
            )

            cambio_recibo = (
                recibo_anterior != nuevo_recibo
                or asesor_anterior.id != nuevo_asesor.id
            )

            if cambio_recibo:

                # Buscar y bloquear el nuevo recibo
                nuevo_registro = Papeleria.objects.select_for_update().filter(
                    tipo_documento=3,
                    valor=nuevo_recibo,
                    id_asesor=nuevo_asesor
                ).first()

                if not nuevo_registro:
                    raise serializers.ValidationError({
                        'recibo': 'El nuevo recibo no pertenece al asesor seleccionado.'
                    })

                if nuevo_registro.is_asignado:
                    raise serializers.ValidationError({
                        'recibo': 'El nuevo recibo ya fue utilizado.'
                    })

                # Liberar el recibo anterior
                anterior_registro = Papeleria.objects.select_for_update().filter(
                    tipo_documento=3,
                    valor=recibo_anterior,
                    id_asesor=asesor_anterior
                ).first()

                if anterior_registro:
                    anterior_registro.is_asignado = False
                    anterior_registro.save(update_fields=['is_asignado'])

                # Asignar el nuevo recibo
                nuevo_registro.is_asignado = True
                nuevo_registro.save(update_fields=['is_asignado'])

            return super().update(instance, validated_data)