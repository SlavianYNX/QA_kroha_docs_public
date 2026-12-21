import pma_write
print(pma_write.run_write(
    "UPDATE users SET phone='+79991234567', phone_verified_at='2026-11-30 12:53:42', "
    "phone_otp=NULL, phone_otp_expires=NULL WHERE id=6"))
