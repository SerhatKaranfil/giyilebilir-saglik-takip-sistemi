# Modül 2 ölçüm işlemleri için temel istisna sınıfı.
class MeasurementError(Exception):
    pass


# Geçersiz ölçüm değeri veya metrik verisi için fırlatılan istisna.
class InvalidMeasurementValueError(MeasurementError):
    pass


# Geçersiz ölçüm durum geçişlerinde fırlatılan istisna.
class InvalidStatusTransitionError(MeasurementError):
    pass


# Aranan ölçüm kaydı bulunamadığında fırlatılan istisna.
class MeasurementNotFoundError(MeasurementError):
    pass