# The module in a virtual machine.
{ pkgs, module }:

pkgs.testers.runNixOSTest {
  name = "@name@-module";
  nodes.machine = {
    imports = [ module ];
    services.@name@ = {
      enable = true;
      arguments = [ "machine" ];
    };
  };
  testScript = ''
    machine.wait_for_unit("@name@.service")
    machine.wait_until_succeeds("journalctl --no-pager -u @name@ | grep 'Hello, machine!'", timeout=30)
  '';
}
