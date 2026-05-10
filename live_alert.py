from web3 import Web3
import time

GANACHE_URL = "http://127.0.0.1:7545"

w3 = Web3(Web3.HTTPProvider(GANACHE_URL))

print("Live Alert System Started")

latest_block = w3.eth.block_number

while True:
    current_block = w3.eth.block_number

    if current_block > latest_block:
        print("ALERT: A grade change just happened!")
        latest_block = current_block

    time.sleep(2)
