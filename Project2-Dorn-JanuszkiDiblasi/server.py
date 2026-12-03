import socket
import threading
import time

HOST = "127.0.0.1"
PORT = 12345

# The 5 groups. Group 0 is the public board.
# "members" maps username > that user's socket.
# "messages" is a list of posts, each post is a dictionary.
groups = {
    0: {"name": "public", "members": {}, "messages": []},
    1: {"name": "sports", "members": {}, "messages": []},
    2: {"name": "music", "members": {}, "messages": []},
    3: {"name": "gaming", "members": {}, "messages": []},
    4: {"name": "school", "members": {}, "messages": []},
}

# Every username currently connected to the server
names_in_use = []

# Only one thread at a time can use the shared data above
lock = threading.Lock()


# Send one line of text to one client
def send_line(sock, text):
    sock.sendall((text + "\n").encode())

# Send the list of available groups to a client
def send_group_list(client_socket):
    pieces = []
    for group_id in groups:
        pieces.append(str(group_id) + ":" + groups[group_id]["name"])
    send_line(client_socket, "GROUPLIST " + ",".join(pieces))


# Turn "0" or "public" into a group id, returns None if not found.
def find_group(text):
    if text.isdigit() and int(text) in groups:
        return int(text)
    for group_id in groups:
        if groups[group_id]["name"] == text:
            return group_id
    return None


# Send a line to everyone in a group except one person.
# Pass None as skip_name to send to everyone.
def send_to_group(group_id, text, skip_name):
    members = groups[group_id]["members"]
    for member_name in members:
        if member_name != skip_name:
            send_line(members[member_name], text)


# Make the preview line: group, id, sender, date, subject
def make_preview(group_id, message):
    return ("POSTED " + str(group_id) + " " + str(message["id"]) + ", "
            + message["sender"] + ", " + message["date"] + ", " + message["subject"])


# Check that the group exists and the user is in it
# Returns the group id, or None (after sending an error to the client
def get_my_group(client_socket, my_name, group_text):
    group_id = find_group(group_text)
    if group_id is None:
        send_line(client_socket, "ERR no such group")
        return None
    if my_name not in groups[group_id]["members"]:
        send_line(client_socket, "ERR you are not in that group")
        return None
    return group_id


# This function runs once for each client that connects
def handle_client(client_socket):
    reader = client_socket.makefile("r")
    my_name = None

    while True:
        # Read one line and if the client crashed, treat it like leaving.
        try:
            line = reader.readline()
        except OSError:
            line = ""
        if line == "":
            break
        line = line.strip()
        if line == "":
            continue

        # Split "JOIN 0" into command "JOIN" and rest "0"
        parts = line.split(" ", 1)
        command = parts[0]
        rest = ""
        if len(parts) > 1:
            rest = parts[1]

        with lock:
            if command == "NAME":
                if my_name is not None:
                    send_line(client_socket, "ERR you already picked a name")
                elif rest == "" or " " in rest or "," in rest:
                    send_line(client_socket, "ERR name cannot be empty or have spaces or commas")
                elif rest in names_in_use:
                    send_line(client_socket, "ERR that name is taken")
                else:
                    my_name = rest
                    names_in_use.append(my_name)
                    send_line(client_socket, "OK welcome " + my_name)
                    send_group_list(client_socket)

            elif my_name is None:
                send_line(client_socket, "ERR send NAME first")

            elif command == "GROUPS":
                send_group_list(client_socket)

            elif command == "JOIN":
                group_id = find_group(rest)
                if group_id is None:
                    send_line(client_socket, "ERR no such group")
                elif my_name in groups[group_id]["members"]:
                    send_line(client_socket, "ERR you are already in that group")
                else:
                    group = groups[group_id]

                    # Get the list of existing users before adding the new user
                    names = ",".join(group["members"].keys())

                    group["members"][my_name] = client_socket
                    print(my_name + " joined " + group["name"])
                    send_line(client_socket, "OK joined " + group["name"])

                    # Show the list of previously joined users
                    send_line(client_socket, "USERLIST " + str(group_id) + " " + names)

                    # Show the last 2 messages
                    for message in group["messages"][-2:]:
                        send_line(client_socket, make_preview(group_id, message))

                    # Tell everyone else
                    send_to_group(group_id, "INFO " + my_name + " joined " + group["name"], my_name)

            elif command == "USERS":
                group_id = get_my_group(client_socket, my_name, rest)
                if group_id is not None:
                    names = ",".join(groups[group_id]["members"].keys())
                    send_line(client_socket, "USERLIST " + str(group_id) + " " + names)

            elif command == "LEAVE":
                group_id = get_my_group(client_socket, my_name, rest)
                if group_id is not None:
                    group = groups[group_id]
                    del group["members"][my_name]
                    print(my_name + " left " + group["name"])
                    send_line(client_socket, "OK left " + group["name"])
                    send_to_group(group_id, "INFO " + my_name + " left " + group["name"], my_name)

            elif command == "POST":
                # rest looks like: "0 subject|body"
                post_parts = rest.split(" ", 1)
                if len(post_parts) < 2 or "|" not in post_parts[1]:
                    send_line(client_socket, "ERR usage: POST <group> <subject>|<body>")
                else:
                    group_id = get_my_group(client_socket, my_name, post_parts[0])
                    if group_id is not None:
                        subject_and_body = post_parts[1].split("|", 1)
                        message = {
                            "id": len(groups[group_id]["messages"]) + 1,
                            "sender": my_name,
                            "date": time.strftime("%Y-%m-%d %H:%M:%S"),
                            "subject": subject_and_body[0].strip(),
                            "body": subject_and_body[1].strip(),
                        }
                        groups[group_id]["messages"].append(message)
                        # Everyone in the group sees the preview, including the poster
                        send_to_group(group_id, make_preview(group_id, message), None)

            elif command == "MSG":
                # rest looks like: "0 3"
                msg_parts = rest.split()
                if len(msg_parts) != 2 or not msg_parts[1].isdigit():
                    send_line(client_socket, "ERR usage: MSG <group> <id>")
                else:
                    group_id = get_my_group(client_socket, my_name, msg_parts[0])
                    if group_id is not None:
                        message_id = int(msg_parts[1])
                        all_messages = groups[group_id]["messages"]
                        if message_id < 1 or message_id > len(all_messages):
                            send_line(client_socket, "ERR no message with that id")
                        else:
                            message = all_messages[message_id - 1]
                            send_line(client_socket, "CONTENT " + str(group_id) + " "
                                      + str(message_id) + " " + message["body"])

            elif command == "EXIT":
                send_line(client_socket, "OK bye")
                break

            else:
                send_line(client_socket, "ERR unknown command")

    # The client is leaving, remove them from every group
    with lock:
        if my_name is not None:
            for group_id in groups:
                if my_name in groups[group_id]["members"]:
                    del groups[group_id]["members"][my_name]
                    send_to_group(group_id, "INFO " + my_name + " left " + groups[group_id]["name"], my_name)
            names_in_use.remove(my_name)
    client_socket.close()
    if my_name is None:
        print("A client left before picking a name")
    else:
        print(my_name + " left")


# Make the server socket and start listening
server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server_socket.bind((HOST, PORT))
server_socket.listen()
print("Server is listening on port", PORT)

# Wait for clients forever
while True:
    client_socket, address = server_socket.accept()
    print("New client from", address)
    thread = threading.Thread(target=handle_client, args=(client_socket,))
    thread.start()