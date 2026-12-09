class MeasurementError(Exception):
    """Modül 2 ölçüm işlemleri için temel istisna sınıfı."""


class InvalidMeasurementValueError(MeasurementError):
    """Geçersiz ölçüm değeri veya metrik verisi için fırlatılan istisna."""


class InvalidStatusTransitionError(MeasurementError):
    """Geçersiz ölçüm durum geçişlerinde fırlatılan istisna."""


class MeasurementNotFoundError(MeasurementError):
    """Aranan ölçüm kaydı bulunamadığında fırlatılan istisna."""