import ansys.fluent.core as pyfluent
from ansys.fluent.core import fluent_connection

# Permanent monkey-patch for local TCP transport on Linux
if not getattr(fluent_connection, "_is_patched", False):
    _original_get_channel = fluent_connection._get_channel

    def _patched_get_channel(ip, port, uds_fullpath, allow_remote_host, certificates_folder, insecure_mode, inside_container):
        if uds_fullpath is not None:
            return _original_get_channel(ip, port, uds_fullpath, allow_remote_host, certificates_folder, insecure_mode, inside_container)
        
        max_message_length = fluent_connection._get_max_c_int_limit()
        options = [
            ("grpc.max_send_message_length", max_message_length),
            ("grpc.max_receive_message_length", max_message_length),
        ]
        return fluent_connection.create_channel(
            transport_mode="insecure",
            host=ip or "127.0.0.1",
            port=port,
            grpc_options=options,
        )

    fluent_connection._get_channel = _patched_get_channel
    fluent_connection._is_patched = True
