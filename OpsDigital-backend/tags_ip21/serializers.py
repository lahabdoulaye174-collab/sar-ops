from rest_framework import serializers
from .models import Ip21TagConfig


class Ip21TagConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ip21TagConfig
        fields = ['feuille_id', 'field_key', 'source', 'ip21_tag', 'sap_matnr', 'sap_plant', 'sap_lot']
