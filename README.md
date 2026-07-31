# tao-wallet-recovery
A lightweight Python recovery tool designed to help TAO (Bittensor) users who are missing the final words of their 24-word seed phrase.

The Problem:
During the initial TAO wallet setup, a known screen resolution issue on certain devices (particularly at default font sizes) can push the 23rd and 24th words off the bottom of the screen. Users who don't realize there should be exactly 24 words often write down only the visible words, rendering their backup completely useless when they try to restore their wallet later.

The Solution:
This script takes your known words and your public TAO wallet address, and brute-forces the missing gaps. By utilizing your computer's multi-core processing, it quickly tests combinations against the BIP39 wordlist and checksum validations to find the exact match.

Note: Due to the exponential, practically infinite number of combinations, calculating a maximum of two missing words is the mathematical limit of what is computationally possible.
