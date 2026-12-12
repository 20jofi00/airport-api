from rest_framework import serializers


from airport.models import Airport, Airplane, AirplaneType


class AirportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Airport
        fields = ("id", "name", "city", "country", "iata_code")


class AirplaneTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = AirplaneType
        fields = ("id", "name")


class AirplaneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Airplane
        fields = (
            "id",
            "name",
            "registration_number",
            "rows",
            "seats_in_row",
            "airplane_type",
            "capacity",
        )
        read_only_fields = ("id", "capacity")



