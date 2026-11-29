package fr.juke.util;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.server.permissions.Permissions;

/**
 * 1.21.1 checks permissions with {@code hasPermission(int)}; 1.21.11 and 26.x use
 * {@code permissions().hasPermission(...)}. This file is carried per row so the rest of the
 * mod is one shared copy per loader.
 */
public final class PermissionUtil {
    private PermissionUtil() {
    }

    public static boolean isOperator(CommandSourceStack source) {
        return source.permissions().hasPermission(Permissions.COMMANDS_GAMEMASTER);
    }
}
