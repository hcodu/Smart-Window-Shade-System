import RPi.GPIO as GPIO

EN = 7

GPIO.setmode(GPIO.BCM)

GPIO.setup(EN, GPIO.OUT)

GPIO.output(EN, 1)
