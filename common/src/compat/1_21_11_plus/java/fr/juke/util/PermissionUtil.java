package fr.juke.util;

import java.util.function.Predicate;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.server.permissions.PermissionCheck;
import net.minecraft.server.permissions.Permissions;

/**
 * 1.21.1 checks permissions with {@code hasPermission(int)}; 1.21.11 and 26.x use
 * {@code permissions().hasPermission(...)} and {@code Commands.hasPermission(...)} (required by
 * 26.4's {@code CommandBox} permission check converter). This file is carried per row so the
 * rest of the mod is one shared copy per loader.
 */
public final class PermissionUtil {
    private PermissionUtil() {
    }

    public static boolean isOperator(CommandSourceStack source) {
        return source.permissions().hasPermission(Permissions.COMMANDS_GAMEMASTER);
    }

    public static Predicate<CommandSourceStack> operatorRequirement() {
        return Commands.hasPermission(new PermissionCheck.Require(Permissions.COMMANDS_GAMEMASTER));
    }
}
