{ self }:
{
  config,
  lib,
  pkgs,
  utils,
  ...
}:

let
  cfg = config.services.@name@;
in
{
  options.services.@name@ = {
    enable = lib.mkEnableOption "@name@";

    package = lib.mkOption {
      type = lib.types.package;
      default = self.packages.${pkgs.stdenv.hostPlatform.system}.default;
      defaultText = lib.literalExpression "@name@.packages.\${system}.default";
      description = "The package to use.";
    };

    arguments = lib.mkOption {
      type = lib.types.listOf lib.types.str;
      default = [ ];
      description = "Arguments of the program.";
    };
  };

  config = lib.mkIf cfg.enable {
    systemd.services.@name@ = {
      description = "@description@";
      wantedBy = [ "multi-user.target" ];
      serviceConfig = {
        ExecStart = utils.escapeSystemdExecArgs ([ (lib.getExe cfg.package) ] ++ cfg.arguments);
        # For a program that keeps running: Type "exec" (or "notify"), Restart
        # "on-failure", and no RemainAfterExit.
        Type = "oneshot";
        RemainAfterExit = true;

        # Take back only what it needs, such as StateDirectory for its data.
        DynamicUser = true;
        CapabilityBoundingSet = "";
        LockPersonality = true;
        NoNewPrivileges = true;
        PrivateDevices = true;
        ProtectClock = true;
        ProtectControlGroups = true;
        ProtectHome = true;
        ProtectHostname = true;
        ProtectKernelLogs = true;
        ProtectKernelModules = true;
        ProtectKernelTunables = true;
        RestrictNamespaces = true;
        SystemCallArchitectures = "native";
        SystemCallFilter = [ "@system-service" ];
      };
    };
  };
}
