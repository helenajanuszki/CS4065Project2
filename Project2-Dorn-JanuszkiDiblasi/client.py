import socket
import threading


# This runs in its own thread, it prints every line the server sends.
# def listen_to_server(reader):
#     while True:
#         try:
#             line = reader.readline()
#         except OSError:
#             line = ""
#         if line == "":
#             print("Disconnected from server")
#             break
#         print(line.strip())

# This runs in its own thread, it prints every line the server sends.
# Cleaned up to display the available groups in a readable format.
# This runs in its own thread, it prints every line the server sends.
def listen_to_server(reader):
    while True:
        try:
            line = reader.readline()
        except OSError:
            line = ""

        if line == "":
            print("Disconnected from server")
            break

        # Display the available groups in a readable format
        if line.startswith("GROUPLIST "):
            group_list = line.strip()[10:].split(",")
            output = ["\nAvailable groups:"]

            for group in group_list:
                group_id, group_name = group.split(":", 1)
                output.append("  " + group_id + " - " + group_name)

            print("\n".join(output) + "\n")

        # Display the users in a group in a readable format
        elif line.startswith("USERLIST "):
            parts = line.strip().split(" ", 2)
            group_id = parts[1]

            output = ["\nUsers in group " + group_id + ":"]

            # Check if there are any users in the list
            if len(parts) == 3 and parts[2]:
                users = parts[2].split(",")

                for user in users:
                    output.append("  - " + user)
            else:
                output.append("  No other users")

            print("\n".join(output) + "\n")

        # Display all other server responses normally
        else:
            print(line.strip())


# Send one line of text to the server
def send_line(sock, text):
    sock.sendall((text + "\n").encode())


# Turn "subject | body" into "subject|body", returns None if there is no "|".
def make_post_text(text):
    if "|" not in text:
        return None
    pieces = text.split("|", 1)
    return pieces[0].strip() + "|" + pieces[1].strip()


def print_help():
    print("Commands:")
    print("  %join                          join the public board")
    print("  %post subject | body           post to the public board")
    print("  %users                         list users on the public board")
    print("  %message <id>                  read a message from the public board")
    print("  %leave                         leave the public board")
    print("  %groups                        list all groups")
    print("  %groupjoin <group>             join a group (id or name)")
    print("  %grouppost <group> subject | body")
    print("  %groupusers <group>")
    print("  %groupmessage <group> <id>")
    print("  %groupleave <group>")
    print("  %help                          show this list")
    print("  %exit                          disconnect and quit")


# Step 1: Connect
print("Type: %connect <address> <port>")
client_socket = None
while client_socket is None:
    command = input()
    parts = command.split()
    if len(parts) == 3 and parts[0] == "%connect":
        try:
            new_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            new_socket.connect((parts[1], int(parts[2])))
            client_socket = new_socket
        except (OSError, ValueError):
            print("Could not connect. Try again.")
    else:
        print("Usage: %connect <address> <port>")

reader = client_socket.makefile("r")

# Step 2: Pick a username (keep asking until the server accepts it)
while True:
    name = input("Enter a username: ")
    send_line(client_socket, "NAME " + name)
    reply = reader.readline().strip()
    print(reply)
    if reply.startswith("OK"):
        break

# Step 3: Start listening for server messages
listener = threading.Thread(target=listen_to_server, args=(reader,), daemon=True)
listener.start()

print_help()

# Step 4: Read what the user types
while True:
    text = input()

    if text == "%help":
        print_help()

    elif text == "%join":
        send_line(client_socket, "JOIN 0")

    elif text.startswith("%groupjoin "):
        send_line(client_socket, "JOIN " + text[len("%groupjoin "):].strip())

    elif text == "%groups":
        send_line(client_socket, "GROUPS")

    elif text == "%users":
        send_line(client_socket, "USERS 0")

    elif text.startswith("%groupusers "):
        send_line(client_socket, "USERS " + text[len("%groupusers "):].strip())

    elif text == "%leave":
        send_line(client_socket, "LEAVE 0")

    elif text.startswith("%groupleave "):
        send_line(client_socket, "LEAVE " + text[len("%groupleave "):].strip())

    elif text.startswith("%post "):
        post_text = make_post_text(text[len("%post "):])
        if post_text is None:
            print("Usage: %post subject | body")
        else:
            send_line(client_socket, "POST 0 " + post_text)

    elif text.startswith("%grouppost "):
        # The first word is the group, the rest is "subject | body"
        pieces = text[len("%grouppost "):].split(" ", 1)
        if len(pieces) < 2 or make_post_text(pieces[1]) is None:
            print("Usage: %grouppost <group> subject | body")
        else:
            send_line(client_socket, "POST " + pieces[0] + " " + make_post_text(pieces[1]))

    elif text.startswith("%message "):
        send_line(client_socket, "MSG 0 " + text[len("%message "):].strip())

    elif text.startswith("%groupmessage "):
        send_line(client_socket, "MSG " + text[len("%groupmessage "):].strip())

    elif text == "%exit":
        send_line(client_socket, "EXIT")
        break

    else:
        print("Unknown command. Type %help")