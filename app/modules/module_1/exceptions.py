
# Cihaz yönetim modülü için temel istisna sınıfı
class DeviceModuleError(Exception):
    def __init__(self, message: str, device_id: str | None = None) -> None:
        self.message = message
        self.device_id = device_id
        super().__init__(f"[{device_id}] {message}" if device_id else message)


# Geçersiz cihaz verisi veya alan doğrulama hatalarında fırlatılır
class InvalidDeviceDataError(DeviceModuleError, ValueError):
    def __init__(self, message: str, field_name: str | None = None, device_id: str | None = None):
        self.field_name = field_name
        super().__init__(message, device_id=device_id)


# İzin verilmeyen bir durum geçişi denendiğinde fırlatılır
class InvalidStatusTransitionError(DeviceModuleError):
    def __init__(self, current_status: str, target_status: str, device_id: str | None = None, message: str | None = None):
        self.current_status = current_status
        self.target_status = target_status
        final_msg = message or f"'{current_status}' durumundan '{target_status}' durumuna geçiş yapılamaz."
        super().__init__(final_msg, device_id=device_id)


# Kullanımdan kaldırılmış bir cihaz üzerinde işlem denendiğinde fırlatılır
class DeviceRetiredError(DeviceModuleError):
    def __init__(self, device_id: str | None = None,operation: str | None = None,message: str | None = None):
        self.operation = operation
        default_msg = (
            f"Kullanımdan kaldırılmış cihaz üzerinde '{operation}' işlemi yapılamaz."
            if operation
            else "Kullanımdan kaldırılmış cihaz üzerinde değişiklik yapılamaz.")
        super().__init__(message or default_msg, device_id=device_id)


# Kayıtlarda istenen kimliğe sahip cihaz bulunamadığında fırlatılır
class DeviceNotFoundError(DeviceModuleError):
    def __init__(self, device_id: str, message: str | None = None):
        super().__init__(message or "Belirtilen kimliğe sahip cihaz bulunamadı.", device_id=device_id)


# Aynı kimlikte bir cihaz tekrar eklenmek istendiğinde fırlatılır
class DuplicateDeviceError(DeviceModuleError):
    def __init__(self, device_id: str, message: str | None = None):
        super().__init__(message or "Bu kimliğe sahip cihaz zaten kayıtlı.", device_id=device_id)