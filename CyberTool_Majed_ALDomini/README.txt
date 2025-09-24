Directory Brute-Forcer
======================
A simple tool to brute-force directories and files on a web server.
It attempts to discover hidden paths by sending HTTP requests.

Requirements
------------
- Python 3.x
- requests module (install via: pip install requests)
- A wordlist file containing potential directories/files

Usage
-----
python dir_bruteforcer.py <target_url> <wordlist_file>

Example:
python dir_bruteforcer.py http://example.com wordlist.txt

Notes
-----
- Only use this tool on servers you own or have explicit permission to test.
- Unauthorized use against other servers may be illegal.
- Ensure the wordlist file is properly formatted (one path per line).

Author
------
Majed AL-Domini
majedaldomini9@gmail.com
