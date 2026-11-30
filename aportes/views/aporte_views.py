from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from aportes.models import Aporte
from afiliaciones.models import Afiliacion
from aportes.serializers import AporteSerializer
from django.db.models import Sum
from django.db import transaction
from bodega.models import Papeleria

class AporteView(APIView):
    def get(self, request, afiliacion_id):
        try:
            afiliacion=Afiliacion.objects.get(id=afiliacion_id)
        except Afiliacion.DoesNotExist:
            return Response({
                "message":"No existe la afiliacion con ese id"
            },status=status.HTTP_404_NOT_FOUND)
        aportes=Aporte.objects.filter(id_afiliacion_id=afiliacion_id)
        serializer=AporteSerializer(aportes, many=True)
        total_abonos=aportes.aggregate(total=Sum('abono'))['total'] or 0
        saldo_actual = afiliacion.valor - total_abonos
        return Response({
            "message":"Lista de aportes por afiliacion",
            "tota_abonos":total_abonos,
            "saldo_actual":saldo_actual,
            "data":serializer.data
        },status=status.HTTP_200_OK)
    
    def post(self, request):
        serializer=AporteSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(id_usuario=request.user) 
            return Response({
                "message":"Aporte creado exitosamente",
                "data":serializer.data
            },status=status.HTTP_201_CREATED)
        return Response({
            "message":"Error de validaciones",
            "errors":serializer.errors
        },status=status.HTTP_400_BAD_REQUEST)

class AporteDetalle(APIView):
    def patch(self, request, id):
        try:
            aporte=Aporte.objects.get(id=id)
        except Aporte.DoesNotExist:
            return Response({
                "message":"El aporte no existe con ese id"
            },status=status.HTTP_404_NOT_FOUND)
        serializer=AporteSerializer(aporte, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message":"aporte actualizado correctamente",
                "data":serializer.data
            },status=status.HTTP_200_OK)
        return Response({
            "message":"error de validaciones",
            "errors":serializer.errors
        },status=status.HTTP_400_BAD_REQUEST)
    
    def delete(self, request, id):
        try:
            with transaction.atomic():

                aporte = Aporte.objects.select_for_update().get(id=id)

                # Buscar el recibo utilizado por el aporte
                papeleria = Papeleria.objects.select_for_update().filter(
                    tipo_documento=3,
                    valor=aporte.recibo,
                    id_asesor=aporte.id_asesor,
                    is_asignado=True
                ).first()

                # Liberar el recibo
                if papeleria:
                    papeleria.is_asignado = False
                    papeleria.save(update_fields=['is_asignado'])

                # Eliminar el aporte
                aporte.delete()

            return Response({
                "message": "Aporte eliminado exitosamente"
            }, status=status.HTTP_200_OK)

        except Aporte.DoesNotExist:
            return Response({
                "message": "No existe el aporte con ese id"
            }, status=status.HTTP_404_NOT_FOUND)